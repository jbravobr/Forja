"""The mutation check by Google's method, as Go is judged: the lines of the diff, one mutant for a
line, no arid node, no score, and the mutant that lives handed over once. The tests and the
coverage are made up here; ``tests/languages/go/test_mutation.py`` runs the real ones."""

import asyncio
from collections.abc import Callable, Sequence
from dataclasses import replace
from pathlib import Path

import pytest

from forja.checks.base import Undecided
from forja.checks.changes import Changes
from forja.checks.coverage import CoverageShare
from forja.checks.mutation import ON_THE_ENGINE, MutationCheck, chosen_mutants
from forja.core.gates import GateInput
from forja.core.gates.models import (
    Approved,
    FindingKind,
    GateResult,
    Inconclusive,
    InconclusiveReason,
    Rejected,
)
from forja.core.reports.formats import ReportFormat
from forja.core.reports.models import (
    CoverageReport,
    FileCoverage,
    MutantResult,
    MutantStatus,
    MutationReport,
    ToolMutant,
)
from forja.mutation.executor import Mutant

GO = (
    "package p\n\n"
    "func F(a, b int) int {\n"
    "\tlog.Print(a + b)\n"  # 4: arid
    "\tif a > b {\n"  # 5
    "\t\treturn a - b\n"  # 6
    "\t}\n"
    "\treturn a * b\n"  # 8
    "}\n"
)
PYTHON = "def f(a, b):\n    if a > b:\n        return a - b\n    return a * b\n"
ALL = frozenset({4, 5, 6, 8})


def patch(path: str, first: int, count: int) -> tuple[str, ...]:
    head = (f"diff --git a/{path} b/{path}", f"--- a/{path}", f"+++ b/{path}")
    return (*head, f"@@ -{first - 1},0 +{first},{count} @@", *("+new" for _ in range(count)))


class Judged:
    """A check over one file whose coverage and whose runs of mutants are scripted: the mutants
    of the lines in ``survive`` live, the others are killed."""

    def __init__(
        self,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
        *,
        survive: frozenset[int] = frozenset(),
        covered: frozenset[int] = ALL,
        charged: bool = False,
        language: str = "go",
        unseen: bool = False,
    ) -> None:
        self.ran: list[Mutant] = []
        path = "p.go" if language == "go" else "m.py"
        (tmp_path / path).write_text(GO if language == "go" else PYTHON, encoding="utf-8")
        seen = FileCoverage(covered=covered, missed=ALL - covered)
        report = CoverageReport({} if unseen else {path: seen})

        async def coverage(*args: object) -> CoverageReport:
            return report

        async def run(
            check: MutationCheck, data: GateInput, mutants: list[Mutant], share: CoverageShare
        ) -> MutationReport:
            self.ran += mutants
            return MutationReport(
                tuple(
                    MutantResult(
                        m.file,
                        m.line,
                        m.change,
                        MutantStatus.SURVIVED if m.line in survive else MutantStatus.KILLED,
                        m.function,
                    )
                    for m in mutants
                )
            )

        monkeypatch.setattr("forja.checks.mutation.run_coverage", coverage)
        monkeypatch.setattr(MutationCheck, "_run", run)
        first, count = (4, 5) if language == "go" else (2, 3)
        self.check = MutationCheck(
            None,  # type: ignore[arg-type]
            None,  # type: ignore[arg-type]
            tmp_path,
            Changes((), count, patch(path, first, count), ()),
            (path,),
            {},
            language=language,
            seed="run",
            charged=charged,
        )

    def result(self, **values: object) -> GateResult:
        data = GateInput(Path("."), "c" * 40, "t", "s", "a", values=values)  # type: ignore[arg-type]
        return asyncio.run(self.check.evaluate(data))

    def protects(self, lines: frozenset[int]) -> bool:
        data = GateInput(Path("."), "c" * 40, "t", "s", "a")
        return asyncio.run(self.check.protects(data, {"p.go": lines}))


def test_go_is_the_language_the_engine_of_the_forja_makes_the_mutants_of() -> None:
    assert frozenset({"go"}) == ON_THE_ENGINE


def test_the_mutants_are_one_for_each_changed_line_a_test_runs_outside_arid_code(
    tmp_path: Path,
) -> None:
    (tmp_path / "p.go").write_text(GO, encoding="utf-8")
    coverage = CoverageReport({"p.go": FileCoverage(covered=frozenset({3, 4, 5, 6}))})
    lines = {"p.go": frozenset({4, 5, 6, 8})}

    mutants = chosen_mutants(tmp_path, lines, coverage, "run")

    # not the log line, which is arid, nor line 8, which no test runs
    assert [(m.line, m.change) for m in mutants] == [(5, "> -> >="), (6, "- -> +")]
    assert all(m.covered for m in mutants)
    assert mutants[1].mutated.decode("utf-8") == GO.replace("a - b", "a + b")
    # a line the attempt did not change gets no mutant, whatever is on it
    assert [
        m.line for m in chosen_mutants(tmp_path, {"p.go": frozenset({6})}, coverage, "run")
    ] == [6]


BRANCHES = (
    "package p\n\n"
    "func F(a, b int) int {\n"
    "\tif a > b {\n"  # 4
    "\t\tb++\n"  # 5
    "\t} else {\n"  # 6: the profile of Go counts it with the block before it
    "\t\tb--\n"  # 7
    "\t}\n"
    "\treturn b\n"
    "}\n"
)


def test_a_statement_is_taken_out_and_a_block_only_where_a_test_runs_what_is_in_it(
    tmp_path: Path,
) -> None:
    (tmp_path / "p.go").write_text(BRANCHES, encoding="utf-8")
    lines = {"p.go": frozenset({5, 6, 7})}
    only_then = CoverageReport({"p.go": FileCoverage(covered=frozenset({4, 5, 6}))})
    both = CoverageReport({"p.go": FileCoverage(covered=frozenset({4, 5, 6, 7}))})

    reached = chosen_mutants(tmp_path, lines, both, "run")

    assert [(m.line, m.change, m.lines) for m in reached] == [
        (5, "delete b++", (5,)),
        (6, "empty the block", (7,)),
        (7, "delete b--", (7,)),
    ]
    assert reached[0].mutated.decode("utf-8") == BRANCHES.replace("b++", "")
    assert reached[1].mutated.decode("utf-8") == BRANCHES.replace("{\n\t\tb--\n\t}", "{}")
    # no test runs the ``else``: the line it opens on ran, and what it holds did not
    assert [m.line for m in chosen_mutants(tmp_path, lines, only_then, "run")] == [5]


def test_a_file_gets_seven_mutants_though_more_of_its_lines_changed(tmp_path: Path) -> None:
    body = "".join(f"\tif a > {n} {{\n\t\tb += {n}\n\t}}\n" for n in range(2, 14))
    (tmp_path / "p.go").write_text(
        f"package p\n\nfunc F(a, b int) int {{\n{body}\treturn b\n}}\n", encoding="utf-8"
    )
    every = frozenset(range(1, 60))
    coverage = CoverageReport({"p.go": FileCoverage(covered=every)})

    mutants = chosen_mutants(tmp_path, {"p.go": every}, coverage, "run")

    assert len(mutants) == 7
    assert len({m.line for m in mutants}) == 7


def test_when_every_chosen_mutant_is_killed_the_attempt_is_approved(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    judged = Judged(tmp_path, monkeypatch)

    assert judged.result() == Approved()
    assert [m.line for m in judged.ran] == [5, 6, 8]


def test_a_mutant_that_lives_reproves_with_a_finding_for_it_and_no_score(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    result = Judged(tmp_path, monkeypatch, survive=frozenset({6})).result()

    assert isinstance(result, Rejected)
    (finding,) = result.findings
    assert finding.target == "p.go:6"
    assert finding.message == "change not noticed (survived): - -> +"
    assert finding.kind is FindingKind.LIVE_MUTANT
    assert finding.measured is None
    assert finding.limit is None


def test_one_mutant_that_lives_among_many_killed_is_enough_and_the_policy_has_no_score_to_lower(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    judged = Judged(tmp_path, monkeypatch, survive=frozenset({8}))

    # two of three killed: a limit on the policy is read by no one, so it does not pass the gate
    result = judged.result(thresholds={"go": {"min_score": 0.10}})

    assert isinstance(result, Rejected)
    assert [finding.target for finding in result.findings] == ["p.go:8"]


def test_once_the_mutants_were_handed_over_the_ones_that_live_are_noted_and_stop_nothing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    result = Judged(tmp_path, monkeypatch, survive=frozenset({5, 6}), charged=True).result()

    assert isinstance(result, Approved)
    assert [(note.target, note.kind) for note in result.notes] == [
        ("p.go:5", FindingKind.LIVE_MUTANT),
        ("p.go:6", FindingKind.LIVE_MUTANT),
    ]


def test_a_changed_line_the_coverage_says_no_test_runs_gets_no_mutant_and_no_finding(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The line with no test is of the coverage check, which comes before this one: only what
    has a test is mutated."""
    judged = Judged(tmp_path, monkeypatch, covered=frozenset({5, 6}))

    assert judged.result() == Approved()
    assert [m.line for m in judged.ran] == [5, 6]

    nothing = Judged(tmp_path, monkeypatch, covered=frozenset())

    assert nothing.result() == Approved()
    assert nothing.ran == []


def test_a_changed_line_of_a_file_the_coverage_never_saw_still_reproves_before_any_mutant_runs(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Also when the line is arid, and also after the mutants were handed over: a line with no
    test is not a mutant that lives."""
    for charged in (False, True):
        judged = Judged(tmp_path, monkeypatch, unseen=True, charged=charged)

        result = judged.result()

        assert isinstance(result, Rejected)
        assert [(f.target, f.kind) for f in result.findings] == [
            (f"p.go:{line}", FindingKind.UNTESTED_LINE) for line in (4, 5, 6, 8)
        ]
        assert judged.ran == []
        assert judged.protects(frozenset({5})) is False


def test_the_planner_is_told_the_tests_protect_lines_whose_chosen_mutants_all_die(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    lines = frozenset({5, 6})

    assert Judged(tmp_path, monkeypatch).protects(lines) is True
    assert Judged(tmp_path, monkeypatch, survive=frozenset({6})).protects(lines) is False
    assert Judged(tmp_path, monkeypatch, survive=frozenset({8})).protects(lines) is True
    # line 6 has no test: the coverage check says it, and here the mutant of line 5 is killed
    assert Judged(tmp_path, monkeypatch, covered=frozenset({5})).protects(lines) is True
    assert Judged(tmp_path, monkeypatch, covered=frozenset()).protects(lines) is True
    # only arid code: nothing to change, and nothing left unprotected
    assert Judged(tmp_path, monkeypatch).protects(frozenset({4})) is True


def test_a_project_of_another_language_that_no_tool_serves_is_inconclusive(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    judged = Judged(tmp_path, monkeypatch, language="python")

    result = judged.result()

    assert isinstance(result, Inconclusive)
    assert result.reason is InconclusiveReason.TOOL_FAILED
    assert "python" in result.detail
    with pytest.raises(Undecided):
        judged.protects(frozenset({2}))


DATA = GateInput(Path("."), "c" * 40, "t", "s", "a")
TS = "export function f(a: number, b: number): number {\n  return a - b;\n}\n"
PY = "def f(a, b):\n    return a - b\n"


class _Tooled:
    """An adapter whose tool makes the mutants of its project; ``lists`` is the shape of a tool
    that lists them and runs the ones it is told to."""

    def __init__(self, lists: bool) -> None:
        self.lists_mutants = lists

    def mutation_tool(self, worktree: Path) -> str:
        return "tool"


def tooled(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    *,
    language: str,
    path: str,
    source: str,
    seen: CoverageReport,
    charged: bool = False,
    lists: bool = False,
) -> MutationCheck:
    (tmp_path / path).write_text(source, encoding="utf-8")

    async def coverage(*args: object) -> CoverageReport:
        return seen

    monkeypatch.setattr("forja.checks.mutation.run_coverage", coverage)
    return MutationCheck(
        None,  # type: ignore[arg-type]
        _Tooled(lists),  # type: ignore[arg-type]
        tmp_path,
        Changes((), 1, patch(path, 2, 1), ()),
        (path,),
        {},
        language=language,
        seed="run",
        charged=charged,
    )


@pytest.mark.parametrize("charged", [False, True])
@pytest.mark.parametrize("status", [MutantStatus.UNCOVERED, MutantStatus.SURVIVED])
def test_a_tool_mutant_no_test_killed_in_a_file_the_coverage_never_saw_is_an_untested_line(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, charged: bool, status: MutantStatus
) -> None:
    mutant = ToolMutant("m.ts", 2, 10, 2, 15, "ArithmeticOperator", "a + b", status)

    async def run_tool(*args: object) -> tuple[ReportFormat, tuple[ToolMutant, ...]]:
        return ReportFormat.MUTATION_ELEMENTS_JSON, (mutant,)

    monkeypatch.setattr("forja.checks.mutation.run_tool", run_tool)
    check = tooled(
        tmp_path,
        monkeypatch,
        language="typescript",
        path="m.ts",
        source=TS,
        seen=CoverageReport({}),
        charged=charged,
    )

    result = asyncio.run(check.evaluate(DATA))

    assert isinstance(result, Rejected)
    assert [(f.target, f.kind) for f in result.findings] == [("m.ts:2", FindingKind.UNTESTED_LINE)]
    assert asyncio.run(check.protects(DATA, {"m.ts": frozenset({2})})) is False


def test_a_tool_mutant_a_test_killed_in_a_file_the_coverage_never_saw_is_no_untested_line(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    mutant = ToolMutant("m.ts", 2, 10, 2, 15, "ArithmeticOperator", "a + b", MutantStatus.KILLED)

    async def run_tool(*args: object) -> tuple[ReportFormat, tuple[ToolMutant, ...]]:
        return ReportFormat.MUTATION_ELEMENTS_JSON, (mutant,)

    monkeypatch.setattr("forja.checks.mutation.run_tool", run_tool)
    unseen = CoverageReport({})
    check = tooled(
        tmp_path, monkeypatch, language="typescript", path="m.ts", source=TS, seen=unseen
    )

    # a test killed it, so a test reaches the line, whatever the coverage report left out
    assert asyncio.run(check.evaluate(DATA)) == Approved()


def test_the_same_tool_mutant_in_a_file_the_coverage_saw_is_a_live_mutant(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    mutant = ToolMutant("m.ts", 2, 10, 2, 15, "ArithmeticOperator", "a + b", MutantStatus.UNCOVERED)

    async def run_tool(*args: object) -> tuple[ReportFormat, tuple[ToolMutant, ...]]:
        return ReportFormat.MUTATION_ELEMENTS_JSON, (mutant,)

    monkeypatch.setattr("forja.checks.mutation.run_tool", run_tool)
    seen = CoverageReport({"m.ts": FileCoverage(covered=frozenset({2}))})
    check = tooled(tmp_path, monkeypatch, language="typescript", path="m.ts", source=TS, seen=seen)

    result = asyncio.run(check.evaluate(DATA))

    assert isinstance(result, Rejected)
    (finding,) = result.findings
    assert finding.target == "m.ts:2"
    assert finding.kind is FindingKind.LIVE_MUTANT
    assert "uncovered" in finding.message


@pytest.mark.parametrize("charged", [False, True])
def test_a_listed_mutant_in_a_file_the_coverage_never_saw_is_untested_and_none_runs(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, charged: bool
) -> None:
    mutant = ToolMutant(
        "m.py",
        2,
        12,
        2,
        17,
        "core/ReplaceBinaryOperator_Add_Sub",
        "",
        MutantStatus.PENDING,
        "a" * 32,
    )
    picked: list[Sequence[str]] = []

    async def run_chosen(
        tools: object,
        adapter: object,
        worktree: Path,
        lines: object,
        tool: str,
        choose: Callable[[Sequence[ToolMutant]], Sequence[str]],
        runner: object,
        workers: int | None = None,
    ) -> tuple[ToolMutant, ...]:
        picked.append(choose([mutant]))
        return ()

    monkeypatch.setattr("forja.checks.mutation.run_chosen", run_chosen)
    check = tooled(
        tmp_path,
        monkeypatch,
        language="python",
        path="m.py",
        source=PY,
        seen=CoverageReport({}),
        charged=charged,
        lists=True,
    )

    result = asyncio.run(check.evaluate(DATA))

    assert picked == [[]]
    assert isinstance(result, Rejected)
    assert [(f.target, f.kind) for f in result.findings] == [("m.py:2", FindingKind.UNTESTED_LINE)]
    assert asyncio.run(check.protects(DATA, {"m.py": frozenset({2})})) is False


def test_a_listed_mutant_in_a_file_the_coverage_saw_is_chosen_and_run(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    mutant = ToolMutant(
        "m.py",
        2,
        12,
        2,
        17,
        "core/ReplaceBinaryOperator_Add_Sub",
        "",
        MutantStatus.PENDING,
        "a" * 32,
    )

    async def run_chosen(
        tools: object,
        adapter: object,
        worktree: Path,
        lines: object,
        tool: str,
        choose: Callable[[Sequence[ToolMutant]], Sequence[str]],
        runner: object,
        workers: int | None = None,
    ) -> tuple[ToolMutant, ...]:
        names = list(choose([mutant]))
        return (replace(mutant, status=MutantStatus.SURVIVED),) if names == [mutant.id] else ()

    monkeypatch.setattr("forja.checks.mutation.run_chosen", run_chosen)
    seen = CoverageReport({"m.py": FileCoverage(covered=frozenset({2}))})
    check = tooled(
        tmp_path, monkeypatch, language="python", path="m.py", source=PY, seen=seen, lists=True
    )

    result = asyncio.run(check.evaluate(DATA))

    assert isinstance(result, Rejected)
    (finding,) = result.findings
    assert (finding.target, finding.kind) == ("m.py:2", FindingKind.LIVE_MUTANT)
