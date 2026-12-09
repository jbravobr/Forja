"""The mutation check where a tool of the language makes and runs the mutants: what the tool is
asked, where it runs, and how what it reports becomes the verdict of the method. The tool is a
script that writes the report it is handed; ``tests/languages/typescript/test_jest_mutation.py``
runs the real one."""

import asyncio
import json
import os
import sys
from dataclasses import dataclass, field, replace
from pathlib import Path

import pytest

from forja.checks import mutation_tool
from forja.checks.changes import Changes
from forja.checks.mutation import MutationCheck
from forja.checks.mutation_tool import tool_of, workers_for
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
from forja.core.reports import MutantStatus, ReportFormat, ReportSpec, ToolMutant
from forja.core.reports.models import CoverageReport, FileCoverage
from forja.core.states import ExecutionState, Level
from tests.checks.support import RUN, sinks
from tests.checks.test_mutation_method import patch
from tests.core.events.support import FakeClock
from tests.mutation.test_tool import at

FAKE_TOOL = str(Path(__file__).with_name("fake_mutation_tool.py"))
REPORT = ".forja-mutation/mutation.json"
SOURCE = (
    "export function f(a: number, b: number): number {\n"
    '  console.log("f", a + b);\n'  # 2: arid
    "  if (a > b) {\n"  # 3
    "    return a - b;\n"  # 4
    "  }\n"
    "  return a * b;\n"  # 6
    "}\n"
)
COVERED = frozenset({2, 3, 4, 6})
STATUS = {
    MutantStatus.KILLED: "Killed",
    MutantStatus.SURVIVED: "Survived",
    MutantStatus.UNCOVERED: "NoCoverage",
    MutantStatus.TIMEOUT: "Timeout",
}


def report_of(*mutants: ToolMutant, file: str = "calc.ts") -> str:
    entries = [
        {
            "id": str(index),
            "mutatorName": m.operator,
            "replacement": m.replacement,
            "status": STATUS[m.status],
            "location": {
                "start": {"line": m.line, "column": m.column},
                "end": {"line": m.end_line, "column": m.end_column},
            },
        }
        for index, m in enumerate(mutants)
    ]
    return json.dumps({"files": {file: {"language": "typescript", "mutants": entries}}})


def lives(target: str, replacement: str, operator: str = "ArithmeticOperator") -> ToolMutant:
    return at(SOURCE, target, operator, replacement)


def dies(target: str, replacement: str, operator: str = "ArithmeticOperator") -> ToolMutant:
    return at(SOURCE, target, operator, replacement, status=MutantStatus.KILLED)


@dataclass
class ToolAdapter:
    """An adapter whose language has a tool for its mutants: the fake one."""

    report_text: str | None = None
    refuses: str | None = None
    exit_code: int = 0
    sleeps: float = 0.0
    spec: ReportSpec | NotSupported = ReportSpec(ReportFormat.MUTATION_ELEMENTS_JSON, REPORT)
    language: str = "typescript"
    requests: list[OperationRequest] = field(default_factory=list)

    def mutation_tool(self, root: Path) -> str | None:
        return "fake-tool"

    def plan(self, operation: Operation, request: OperationRequest) -> CommandPlan | NotSupported:
        assert operation is Operation.MUTATION
        self.requests.append(request)
        if self.refuses is not None:
            return NotSupported("mutation", self.refuses)
        env = {"FAKE_EXIT": str(self.exit_code), "FAKE_SLEEP": str(self.sleeps)}
        if self.report_text is not None:
            env |= {"FAKE_REPORT": self.report_text, "FAKE_REPORT_PATH": REPORT}
        return CommandPlan((sys.executable, FAKE_TOOL), request.root, env_set=env)

    def report(self, operation: Operation) -> ReportSpec | NotSupported:
        return self.spec


class Judged:
    """A check over ``calc.ts``, whose seven lines the attempt wrote, with a scripted coverage."""

    def __init__(
        self,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
        adapter: object,
        *,
        covered: frozenset[int] = COVERED,
        charged: bool = False,
        path: str = "calc.ts",
    ) -> None:
        self.worktree = tmp_path / "worktree"
        (self.worktree / path).parent.mkdir(parents=True)
        (self.worktree / path).write_text(SOURCE, encoding="utf-8", newline="\n")
        self.path = path
        seen = FileCoverage(covered=covered, missed=COVERED - covered)

        async def coverage(*args: object) -> CoverageReport:
            return CoverageReport({path: seen})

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
            Changes((), 7, patch(path, 1, 7), ()),
            (path,),
            dict(os.environ),
            language="typescript",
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


def test_the_tool_is_handed_the_lines_of_the_attempt_in_a_copy_of_the_worktree(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    adapter = ToolAdapter(report_of(dies("a - b", "a + b")))
    judged = Judged(tmp_path, monkeypatch, adapter)

    assert isinstance(judged.result(limits={"workers": 3}), Approved)

    (request,) = adapter.requests
    assert request.lines == (("calc.ts", 1, 7),)
    assert request.workers == 3
    # a copy, with a place outside it for what the tool keeps: nothing of the worktree is used
    assert request.root != judged.worktree
    assert request.root.name == "copy" and not request.root.exists()  # thrown away
    assert request.scratch is not None and request.root not in request.scratch.parents
    assert judged.files() == ["calc.ts"]  # neither the report nor what the tool left beside it


@pytest.mark.parametrize(
    ("processors", "asked", "workers"),
    [
        (64, None, 7),  # seven lines: no more runners than that, however many the processors
        (64, 3, 3),  # the policy asks for fewer
        (64, 40, 7),  # and for more than there are lines
        (4, None, None),  # as many lines as processors, or more: the tool decides
        (7, None, None),
        (4, 2, 2),
        (None, None, None),  # a machine that does not say how many it has
    ],
)
def test_the_tool_never_starts_more_runners_than_there_are_lines_to_mutate(
    processors: int | None, asked: int | None, workers: int | None
) -> None:
    lines = {"a.ts": frozenset({1, 2, 3, 4}), "b.ts": frozenset({9, 10, 11})}
    with pytest.MonkeyPatch.context() as patched:
        patched.setattr(os, "cpu_count", lambda: processors)

        assert workers_for(asked, lines) == workers


def test_one_line_still_gets_one_runner() -> None:
    assert workers_for(None, {"a.ts": frozenset({1})}) == 1
    assert workers_for(5, {"a.ts": frozenset()}) == 1


def test_the_tool_runs_at_low_priority_with_an_hour_to_end(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """One process that takes every processor for minutes, and nobody at the keyboard waits on
    it: it yields to the rest of the machine, as every run of mutants."""
    asked: list[dict[str, object]] = []
    real = Tools.run

    async def recorded(self: Tools, check: str, plan: CommandPlan, **options: object) -> object:
        asked.append({"check": check, **options})
        return await real(self, check, plan, **options)  # type: ignore[arg-type]

    monkeypatch.setattr(Tools, "run", recorded)

    Judged(tmp_path, monkeypatch, ToolAdapter(report_of())).result()

    assert asked == [{"check": "mutation", "timeout": 3600.0, "low_priority": True}]


def test_a_mutant_the_tool_saw_live_reproves_with_a_finding_for_it_and_no_score(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    text = report_of(
        lives("a - b", "a + b"),
        dies("a > b", "a >= b", "EqualityOperator"),
        at(SOURCE, "a * b", replacement="a / b", status=MutantStatus.UNCOVERED),
    )

    result = Judged(tmp_path, monkeypatch, ToolAdapter(text)).result()

    assert isinstance(result, Rejected)
    assert [(f.target, f.kind, f.message, f.measured) for f in result.findings] == [
        (
            "calc.ts:4",
            FindingKind.LIVE_MUTANT,
            "change not noticed (survived): a - b -> a + b",
            None,
        ),
        (
            "calc.ts:6",
            FindingKind.LIVE_MUTANT,
            "change not noticed (uncovered): a * b -> a / b",
            None,
        ),
    ]


def test_once_the_mutants_were_handed_over_the_ones_that_live_are_noted_and_stop_nothing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    adapter = ToolAdapter(report_of(lives("a - b", "a + b")))

    result = Judged(tmp_path, monkeypatch, adapter, charged=True).result()

    assert isinstance(result, Approved)
    assert [note.target for note in result.notes] == ["calc.ts:4"]


def test_a_mutant_in_arid_code_or_out_of_the_lines_of_the_attempt_is_no_finding(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    out_of_the_file = ToolMutant(
        "calc.ts", 30, 1, 30, 4, "ArithmeticOperator", "x", MutantStatus.SURVIVED
    )
    text = report_of(lives("a + b", "a - b"), out_of_the_file)  # the first is in the log line

    assert isinstance(Judged(tmp_path, monkeypatch, ToolAdapter(text)).result(), Approved)


def test_the_tool_is_not_handed_a_changed_line_the_coverage_says_no_test_runs(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The line with no test is of the coverage check: here it gets no mutant, and one the tool
    made on it all the same is no finding."""
    adapter = ToolAdapter(report_of(lives("a - b", "a + b")))
    judged = Judged(tmp_path, monkeypatch, adapter, covered=COVERED - {4})

    assert judged.result() == Approved()
    (request,) = adapter.requests
    assert request.lines == (("calc.ts", 1, 3), ("calc.ts", 5, 7))
    assert judged.protects(frozenset({4})) is True


def test_when_no_changed_line_has_a_test_the_tool_does_not_run(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    adapter = ToolAdapter(report_of())
    judged = Judged(tmp_path, monkeypatch, adapter, covered=frozenset())
    judged.check = replace(judged.check, changes=Changes((), 1, patch("calc.ts", 4, 1), ()))

    assert judged.result() == Approved()
    assert adapter.requests == []


def test_the_planner_is_told_the_tests_protect_lines_no_mutant_of_which_lives(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    protected = Judged(tmp_path / "a", monkeypatch, ToolAdapter(report_of(dies("a - b", "a + b"))))
    weak = Judged(tmp_path / "b", monkeypatch, ToolAdapter(report_of(lives("a - b", "a + b"))))

    assert protected.protects(frozenset({4})) is True
    assert weak.protects(frozenset({4})) is False


@pytest.mark.parametrize(
    ("adapter", "detail"),
    [
        (ToolAdapter(refuses="it is not installed"), "fake-tool cannot run (it is not installed)"),
        (ToolAdapter(report_of(), exit_code=3), "fake-tool ended with 3"),
        (ToolAdapter(None), "the report of fake-tool cannot be read"),
        (ToolAdapter("not a report"), "the report of fake-tool cannot be read"),
        (
            ToolAdapter(report_of(file="../out.ts")),
            "the report of fake-tool cannot be read",
        ),
        (
            ToolAdapter(report_of(), spec=NotSupported("mutation")),
            "fake-tool writes no report the Forja reads",
        ),
    ],
)
def test_a_tool_that_does_not_give_its_report_leaves_the_gate_without_a_verdict(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, adapter: ToolAdapter, detail: str
) -> None:
    result = Judged(tmp_path, monkeypatch, adapter).result()

    assert isinstance(result, Inconclusive)
    assert result.reason is InconclusiveReason.TOOL_FAILED
    assert result.detail.startswith(f"mutation: {detail}")


def test_a_tool_that_does_not_end_is_stopped_and_gives_no_verdict(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(mutation_tool, "TOOL_TIMEOUT", 0.5)
    adapter = ToolAdapter(report_of(), sleeps=30)

    result = Judged(tmp_path, monkeypatch, adapter).result()

    assert isinstance(result, Inconclusive)
    assert result.reason is InconclusiveReason.TIMED_OUT


def test_the_mutants_of_a_project_below_the_root_are_named_as_the_repository_names_them(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    inner = ToolAdapter(report_of(lives("a - b", "a + b")))
    judged = Judged(tmp_path, monkeypatch, ScopedAdapter(inner, "web"), path="web/calc.ts")  # type: ignore[arg-type]

    result = judged.result()

    assert isinstance(result, Rejected)
    assert [f.target for f in result.findings] == ["web/calc.ts:4"]
    (request,) = inner.requests
    assert request.root.name == "web" and request.lines == (("calc.ts", 1, 7),)


def test_a_file_the_rules_cannot_read_leaves_the_gate_without_a_verdict(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    judged = Judged(tmp_path, monkeypatch, ToolAdapter(report_of()))
    # after the lines with no test were looked for: the file is gone when the findings are made
    real = mutation_tool.run_tool

    async def run_and_remove(*args: object, **kwargs: object) -> object:
        found = await real(*args, **kwargs)  # type: ignore[arg-type]
        (judged.worktree / "calc.ts").unlink()
        return found

    monkeypatch.setattr("forja.checks.mutation.run_tool", run_and_remove)

    result = judged.result()

    assert isinstance(result, Inconclusive)
    assert result.reason is InconclusiveReason.UNSUPPORTED_CONSTRUCT
    assert "the rules cannot read calc.ts" in result.detail


def test_only_an_adapter_that_names_a_tool_has_one(tmp_path: Path) -> None:
    class Names:
        def __init__(self, name: object) -> None:
            self.name = name

        def mutation_tool(self, root: Path) -> object:
            return self.name

    assert tool_of(Names("stryker-js"), tmp_path) == "stryker-js"  # type: ignore[arg-type]
    assert tool_of(Names(None), tmp_path) is None  # type: ignore[arg-type]
    assert tool_of(Names(7), tmp_path) is None  # type: ignore[arg-type]
    assert tool_of(object(), tmp_path) is None  # type: ignore[arg-type]
