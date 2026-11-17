"""The mutation check where the tool of the language lists the mutants it can make and runs the
ones it is told to: what it is asked in each of the two steps, which mutants the method chooses,
in how many copies they run, and how what it reports becomes the verdict. The tool is a script
that writes the report it is handed; ``tests/languages/python/test_mutation.py`` runs the real
one."""

import asyncio
import json
import os
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path

import pytest

from forja.checks import mutation_tool
from forja.checks.changes import Changes
from forja.checks.mutation import MutationCheck
from forja.checks.mutation_tool import lists_mutants
from forja.checks.tooling import Tools
from forja.core.adapters import CommandPlan, NotSupported, Operation, OperationRequest
from forja.core.adapters.scoped import ScopedAdapter
from forja.core.events import EventLog
from forja.core.gates import GateInput
from forja.core.gates.models import (
    Approved,
    FindingKind,
    GateResult,
    Inconclusive,
    InconclusiveReason,
    Rejected,
)
from forja.core.reports import ReportFormat, ReportSpec
from forja.core.reports.models import CoverageReport, FileCoverage
from forja.core.states import ExecutionState, Level
from forja.mutation.executor import copy_of as real_copy_of
from tests.checks.support import RUN, sinks
from tests.checks.test_mutation_method import patch
from tests.core.events.support import FakeClock

FAKE_TOOL = str(Path(__file__).with_name("fake_mutation_tool.py"))
REPORT = ".forja-mutation/listed.jsonl"
SOURCE = (
    "def f(a, b):\n"
    '    print("f", a + b)\n'  # 2: arid
    "    if a > b:\n"  # 3
    "        return a - b\n"  # 4
    "    return a * b\n"  # 5
)
COVERED = frozenset({2, 3, 4, 5})
BINARY = "core/ReplaceBinaryOperator_"
# every mutant the tool lists, by the name it runs it by: where it is and the operator
LISTED = {
    "a1": ("+", f"{BINARY}Add_Sub"),  # in the line of the print
    "b2": (">", "core/ReplaceComparisonOperator_Gt_GtE"),
    "c3": ("-", f"{BINARY}Sub_Add"),
    "d4": ("*", f"{BINARY}Mul_Div"),
    "e5": ("-", f"{BINARY}Sub_Pow"),  # of no family of the method
}
CHOSEN = ["b2", "c3", "d4"]


def entry(name: str, outcome: str | None) -> str:
    """The line of the dump for the mutant ``name``: not run yet, or with what the tests did."""
    target, operator = LISTED[name]
    start = SOURCE.index(target)
    line = SOURCE.count("\n", 0, start) + 1
    column = start - (SOURCE.rfind("\n", 0, start) + 1)
    mutation = {
        "module_path": "calc.py",
        "operator_name": operator,
        "occurrence": 0,
        "start_pos": [line, column],
        "end_pos": [line, column + len(target)],
        "operator_args": {},
        "definition_name": "f",
    }
    result = None
    if outcome == "skipped":
        result = {"worker_outcome": "skipped", "output": "", "test_outcome": None, "diff": None}
    elif outcome not in (None, "pending"):
        killed = "killed" if outcome == "timeout" else outcome
        result = {"worker_outcome": "normal", "output": outcome, "test_outcome": killed, "diff": ""}
    return json.dumps([{"job_id": name, "mutations": [mutation]}, result])


@dataclass
class ListingAdapter:
    """An adapter whose language has a tool that lists its mutants and runs the ones it is told
    to: the fake one. ``outcomes`` says what the tests do about each mutant that runs."""

    listed: tuple[str, ...] = tuple(LISTED)
    outcomes: dict[str, str] = field(default_factory=dict)
    tests_pass: bool = True
    tests_refused: str | None = None
    refuses: str | None = None
    exit_of_a_run: int = 0
    # the copy that is told to run this mutant ends in error at once; the others take
    # ``others_take`` seconds and leave a file in ``ended`` when they get to their end
    breaks_on: str | None = None
    others_take: float = 0.0
    ended: Path | None = None
    language: str = "python"
    lists_mutants: bool = True
    requests: list[OperationRequest] = field(default_factory=list)
    baselines: list[OperationRequest] = field(default_factory=list)

    def mutation_tool(self, root: Path) -> str | None:
        return "fake-tool"

    def plan(self, operation: Operation, request: OperationRequest) -> CommandPlan | NotSupported:
        if operation is Operation.TEST:
            self.baselines.append(request)
            if self.tests_refused is not None:
                return NotSupported("test", self.tests_refused)
            code = 0 if self.tests_pass else 1
            return CommandPlan((sys.executable, "-c", f"raise SystemExit({code})"), request.root)
        assert operation is Operation.MUTATION
        self.requests.append(request)
        if self.refuses is not None:
            return NotSupported("mutation", self.refuses)
        env = {"FAKE_REPORT_PATH": REPORT}
        if not request.mutants:
            lines, code = [entry(name, None) for name in self.listed], 0
        else:
            code = self.exit_of_a_run
            lines = [
                entry(
                    name,
                    self.outcomes.get(name, "killed") if name in request.mutants else "skipped",
                )
                for name in self.listed
            ]
            if self.breaks_on in request.mutants:
                code = 3
            elif self.ended is not None:
                env |= {"FAKE_SLEEP": str(self.others_take), "FAKE_DONE": str(self.ended)}
        env |= {"FAKE_EXIT": str(code), "FAKE_REPORT": "\n".join(lines)}
        return CommandPlan((sys.executable, FAKE_TOOL), request.root, env_set=env)

    def report(self, operation: Operation) -> ReportSpec | NotSupported:
        return ReportSpec(ReportFormat.COSMIC_RAY_JSON, REPORT)

    @property
    def listing(self) -> OperationRequest:
        return self.requests[0]

    @property
    def runs(self) -> list[OperationRequest]:
        return self.requests[1:]


class Judged:
    """A check over ``calc.py``, whose five lines the attempt wrote, with a scripted coverage."""

    def __init__(
        self,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
        adapter: object,
        *,
        charged: bool = False,
        path: str = "calc.py",
    ) -> None:
        self.worktree = tmp_path / "worktree"
        (self.worktree / path).parent.mkdir(parents=True)
        (self.worktree / path).write_text(SOURCE, encoding="utf-8", newline="\n")
        self.path = path

        async def coverage(*args: object) -> CoverageReport:
            return CoverageReport({path: FileCoverage(covered=COVERED)})

        monkeypatch.setattr("forja.checks.mutation.run_coverage", coverage)
        log = EventLog.open(tmp_path / "events.jsonl", RUN, clock=FakeClock())
        log.append_transition(Level.EXECUTION, RUN, None, ExecutionState.PREPARING)
        tools = Tools(
            sinks=sinks,
            log=log,
            level=Level.ATTEMPT,
            target="a",
            logs=tmp_path / "tool-logs",
            host_env=dict(os.environ),
        )
        self.check = MutationCheck(
            tools,
            adapter,  # type: ignore[arg-type]
            self.worktree,
            Changes((), 5, patch(path, 1, 5), ()),
            (path,),
            dict(os.environ),
            language="python",
            seed="run",
            charged=charged,
        )

    def result(self, **values: object) -> GateResult:
        data = GateInput(Path("."), "c" * 40, "t", "s", "a", values=values)  # type: ignore[arg-type]
        return asyncio.run(self.check.evaluate(data))

    def protects(self, lines: frozenset[int]) -> bool:
        data = GateInput(Path("."), "c" * 40, "t", "s", "a")
        return asyncio.run(self.check.protects(data, {self.path: lines}))

    def files(self) -> list[str]:
        return sorted(p.relative_to(self.worktree).as_posix() for p in self.worktree.rglob("*"))


def test_the_tool_lists_its_mutants_and_then_runs_the_ones_the_method_chose(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    adapter = ListingAdapter()
    judged = Judged(tmp_path, monkeypatch, adapter)

    assert isinstance(judged.result(limits={"workers": 1}), Approved)

    listing, (run,) = adapter.listing, adapter.runs
    assert listing.lines == (("calc.py", 1, 5),)
    assert listing.mutants == () and listing.timeout is None
    # neither the mutant in the line of the print nor the one of no family
    assert run.mutants == tuple(CHOSEN)
    assert run.lines == listing.lines
    # in a copy, with one place outside it that both steps are told of
    assert listing.root != judged.worktree and listing.root.name == "copy-0"
    assert run.root == listing.root and not run.root.exists()  # thrown away
    assert run.scratch is not None and run.scratch == listing.scratch
    assert listing.root not in run.scratch.parents
    assert judged.files() == ["calc.py"]  # neither the report nor what the tool left beside it


def test_the_tests_run_once_on_the_unchanged_copy_and_set_the_time_of_each_mutant(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    adapter = ListingAdapter()

    Judged(tmp_path, monkeypatch, adapter).result(limits={"workers": 1})

    (baseline,) = adapter.baselines
    (run,) = adapter.runs
    assert baseline.root == adapter.listing.root and baseline.rerun
    # ten times a run of a fraction of a second, and never less than two seconds
    assert run.timeout is not None and 2.0 <= run.timeout < 60.0


def test_with_no_mutant_to_run_nothing_else_runs(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    adapter = ListingAdapter(listed=("a1", "e5"))  # the arid one and the one of no family

    assert isinstance(Judged(tmp_path, monkeypatch, adapter).result(), Approved)

    assert len(adapter.requests) == 1 and adapter.baselines == []


@pytest.mark.parametrize(
    ("processors", "asked", "copies"),
    [
        (64, None, 3),  # three mutants: no more copies than that, however many the processors
        (64, 2, 2),  # the policy asks for fewer
        (64, 40, 3),
        (2, None, 2),
        (None, None, 1),  # a machine that does not say how many it has
        (64, 1, 1),
    ],
)
def test_the_chosen_mutants_are_dealt_out_over_as_many_copies_as_may_work_at_once(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    processors: int | None,
    asked: int | None,
    copies: int,
) -> None:
    adapter = ListingAdapter()
    judged = Judged(tmp_path, monkeypatch, adapter)
    monkeypatch.setattr(os, "cpu_count", lambda: processors)

    result = judged.result(**({} if asked is None else {"limits": {"workers": asked}}))

    assert isinstance(result, Approved)
    runs = adapter.runs
    assert len(runs) == copies
    assert sorted(name for run in runs for name in run.mutants) == CHOSEN  # each one once
    assert all(run.mutants for run in runs)
    assert sorted(run.root.name for run in runs) == [f"copy-{n}" for n in range(copies)]
    assert len({run.scratch for run in runs} | {adapter.listing.scratch}) == 1
    assert len({run.timeout for run in runs}) == 1


def test_a_chosen_mutant_the_tests_let_live_reproves_with_a_finding_for_it_and_no_score(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    adapter = ListingAdapter(outcomes={"c3": "survived", "d4": "survived", "b2": "timeout"})

    result = Judged(tmp_path, monkeypatch, adapter).result()

    assert isinstance(result, Rejected)
    assert [(f.target, f.kind, f.message, f.measured) for f in result.findings] == [
        ("calc.py:4", FindingKind.LIVE_MUTANT, "change not noticed (survived): - -> +", None),
        ("calc.py:5", FindingKind.LIVE_MUTANT, "change not noticed (survived): * -> /", None),
    ]


def test_once_the_mutants_were_handed_over_the_ones_that_live_are_noted_and_stop_nothing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    adapter = ListingAdapter(outcomes={"c3": "survived"})

    result = Judged(tmp_path, monkeypatch, adapter, charged=True).result()

    assert isinstance(result, Approved)
    assert [note.target for note in result.notes] == ["calc.py:4"]


def test_the_planner_is_told_the_tests_protect_lines_no_chosen_mutant_of_which_lives(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    protected = Judged(tmp_path / "a", monkeypatch, ListingAdapter())
    weak = Judged(tmp_path / "b", monkeypatch, ListingAdapter(outcomes={"c3": "survived"}))

    assert protected.protects(frozenset({4})) is True
    assert weak.protects(frozenset({4})) is False


@pytest.mark.parametrize(
    ("adapter", "detail", "steps"),
    [
        (ListingAdapter(refuses="it is not installed"), "fake-tool cannot run", 1),
        (
            ListingAdapter(tests_pass=False),
            "the tests do not pass on the unchanged copy",
            1,  # the list, and no mutant runs
        ),
        (
            ListingAdapter(tests_refused="no runner"),
            "the tests could not run (no runner)",
            1,
        ),
        (
            # a mutant that was to run and is still as it was listed
            ListingAdapter(outcomes={"c3": "pending"}),
            "fake-tool gave no verdict on 1 of the 3 mutants it was told to run",
            2,
        ),
        (ListingAdapter(exit_of_a_run=3), "fake-tool ended with 3", 2),
        (
            ListingAdapter(outcomes={"c3": "skipped"}),
            "fake-tool gave no verdict on 1 of the 3 mutants it was told to run",
            2,
        ),
        (
            ListingAdapter(outcomes={"b2": "incompetent", "d4": "skipped"}),
            "fake-tool gave no verdict on 2 of the 3 mutants it was told to run",
            2,
        ),
    ],
)
def test_a_tool_that_does_not_say_what_became_of_a_chosen_mutant_leaves_no_verdict(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    adapter: ListingAdapter,
    detail: str,
    steps: int,
) -> None:
    result = Judged(tmp_path, monkeypatch, adapter).result(limits={"workers": 1})

    assert isinstance(result, Inconclusive)
    assert result.reason is InconclusiveReason.TOOL_FAILED
    assert result.detail.startswith(f"mutation: {detail}")
    assert len(adapter.requests) == steps


def test_a_copy_that_fails_does_not_stop_the_others_from_running_to_their_end(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    ended = tmp_path / "ended"
    adapter = ListingAdapter(breaks_on="b2", others_take=1.0, ended=ended)
    judged = Judged(tmp_path, monkeypatch, adapter)

    result = judged.result(limits={"workers": 3})

    assert isinstance(result, Inconclusive)
    assert result.detail == "mutation: fake-tool ended with 3"
    assert len(adapter.runs) == 3
    # the two copies that took longer than the one that broke got to their end all the same
    assert sorted(run.name for run in ended.iterdir()) == ["copy-1", "copy-2"]
    assert judged.files() == ["calc.py"]


def test_a_copy_that_cannot_be_made_waits_for_the_others_before_all_are_removed(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    adapter = ListingAdapter()
    judged = Judged(tmp_path, monkeypatch, adapter)
    still_there: list[bool] = []

    def copy_of(worktree: Path, target: Path) -> None:
        if target.name == "copy-1":
            raise OSError("the disk is full")
        if target.name == "copy-2":
            time.sleep(0.5)
            still_there.append(target.parent.is_dir())
        real_copy_of(worktree, target)

    monkeypatch.setattr(mutation_tool, "copy_of", copy_of)

    with pytest.raises(OSError, match="the disk is full"):
        judged.result(limits={"workers": 3})

    assert still_there == [True]
    assert adapter.runs == []  # no mutant ran


def test_the_mutants_of_a_project_below_the_root_are_named_as_the_repository_names_them(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    inner = ListingAdapter(outcomes={"c3": "survived"})
    scoped = ScopedAdapter(inner, "api")  # type: ignore[arg-type]
    judged = Judged(tmp_path, monkeypatch, scoped, path="api/calc.py")

    result = judged.result(limits={"workers": 1})

    assert isinstance(result, Rejected)
    assert [f.target for f in result.findings] == ["api/calc.py:4"]
    listing, (run,) = inner.listing, inner.runs
    assert listing.root.name == "api" and listing.lines == (("calc.py", 1, 5),)
    assert run.mutants == tuple(CHOSEN)


def test_a_file_the_rules_cannot_read_leaves_the_gate_without_a_verdict(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    adapter = ListingAdapter()
    judged = Judged(tmp_path, monkeypatch, adapter)
    real = ListingAdapter.plan

    def plan_and_remove(self: ListingAdapter, operation: Operation, request: OperationRequest):  # type: ignore[no-untyped-def]
        # after the lines with no test were looked for: the file is gone when the choice is made
        (judged.worktree / "calc.py").unlink(missing_ok=True)
        return real(self, operation, request)

    monkeypatch.setattr(ListingAdapter, "plan", plan_and_remove)

    result = judged.result()

    assert isinstance(result, Inconclusive)
    assert result.reason is InconclusiveReason.UNSUPPORTED_CONSTRUCT
    assert "the rules cannot read calc.py" in result.detail


def test_only_an_adapter_that_says_so_has_a_tool_that_lists_its_mutants() -> None:
    class Says:
        def __init__(self, answer: object) -> None:
            self.lists_mutants = answer

    assert lists_mutants(Says(True)) is True  # type: ignore[arg-type]
    assert lists_mutants(Says(False)) is False  # type: ignore[arg-type]
    assert lists_mutants(Says("yes")) is False  # type: ignore[arg-type]
    assert lists_mutants(object()) is False  # type: ignore[arg-type]
    assert lists_mutants(ScopedAdapter(ListingAdapter(), "api")) is True  # type: ignore[arg-type]
