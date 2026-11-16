"""The mutation check by Google's method, as Go is judged: the lines of the diff, one mutant for a
line, no arid node, no score, and the mutant that lives handed over once. The tests and the
coverage are made up here; ``tests/languages/go/test_mutation.py`` runs the real ones."""

import asyncio
from pathlib import Path

import pytest

from forja.checks.changes import Changes
from forja.checks.coverage import CoverageShare
from forja.checks.mutation import BY_THE_METHOD, MutationCheck, chosen_mutants
from forja.core.gates import GateInput
from forja.core.gates.models import Approved, FindingKind, GateResult, Rejected
from forja.core.reports.models import (
    CoverageReport,
    FileCoverage,
    MutantResult,
    MutantStatus,
    MutationReport,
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
    ) -> None:
        self.ran: list[Mutant] = []
        path = "p.go" if language == "go" else "m.py"
        (tmp_path / path).write_text(GO if language == "go" else PYTHON, encoding="utf-8")
        seen = FileCoverage(covered=covered, missed=ALL - covered)
        report = CoverageReport({path: seen})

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


def test_go_is_the_language_judged_by_the_method() -> None:
    assert frozenset({"go"}) == BY_THE_METHOD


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

    # two of three killed: a score of 0.67 would pass a limit of 0.10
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


def test_a_changed_line_no_test_runs_still_reproves_before_any_mutant_runs(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Also when the line is arid, and also after the mutants were handed over: a line with no
    test is not a mutant that lives."""
    for charged in (False, True):
        judged = Judged(tmp_path, monkeypatch, covered=frozenset({5, 6, 8}), charged=charged)

        result = judged.result()

        assert isinstance(result, Rejected)
        assert [(f.target, f.kind) for f in result.findings] == [
            ("p.go:4", FindingKind.UNTESTED_LINE)
        ]
        assert judged.ran == []


def test_the_planner_is_told_the_tests_protect_lines_whose_chosen_mutants_all_die(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    lines = frozenset({5, 6})

    assert Judged(tmp_path, monkeypatch).protects(lines) is True
    assert Judged(tmp_path, monkeypatch, survive=frozenset({6})).protects(lines) is False
    assert Judged(tmp_path, monkeypatch, survive=frozenset({8})).protects(lines) is True
    assert Judged(tmp_path, monkeypatch, covered=frozenset({5})).protects(lines) is False
    # only arid code: nothing to change, and nothing left unprotected
    assert Judged(tmp_path, monkeypatch).protects(frozenset({4})) is True


def test_the_other_languages_are_still_judged_by_the_score(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    alive = frozenset({4})
    covered = frozenset({1, 2, 3, 4})

    def judged(**values: object) -> GateResult:
        scene = Judged(tmp_path, monkeypatch, survive=alive, covered=covered, language="python")
        return scene.result(**values)

    low = judged(thresholds={"python": {"min_score": 0.5}})
    default = judged()

    # one of the three mutants lives: 0.67, enough for a limit of 0.50 and not for the 0.70
    assert low == Approved()
    assert isinstance(default, Rejected)
    assert default.findings[0].measured == 0.67
    assert default.findings[0].limit == 0.70
    assert {finding.kind for finding in default.findings} == {None}
