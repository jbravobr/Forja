"""The coverage check: a line the attempt added that no test runs reproves, one line at a time.
The coverage is made up here; ``tests/languages/<language>/test_coverage_gate.py`` run the real
tool of each language."""

import asyncio
import dataclasses
from pathlib import Path

import pytest

from forja.checks.base import Undecided
from forja.checks.changes import Changes
from forja.checks.coverage import CoverageShare, run_coverage
from forja.checks.coverage_gate import CoverageCheck, untested_lines
from forja.core.gates import GateInput
from forja.core.gates.models import (
    Approved,
    FindingKind,
    GateResult,
    Inconclusive,
    InconclusiveReason,
    NotApplicable,
    Rejected,
)
from forja.core.reports.models import CoverageReport, FileCoverage
from tests.checks.test_mutation_method import patch

DATA = GateInput(Path("."), "c" * 40, "t", "s", "a")
SEEN = FileCoverage(covered=frozenset({4, 5}), missed=frozenset({6, 8, 30}))


def test_the_untested_lines_are_the_ones_the_report_has_as_executable_and_no_test_ran() -> None:
    report = CoverageReport({"a.py": SEEN, "c.py": FileCoverage(covered=frozenset({1}))})
    lines = {
        "a.py": frozenset({4, 6, 7, 8}),  # 7 is not executable: a blank line, a comment
        "b.py": frozenset({1, 2}),  # the report never saw it, and says nothing of its lines
        "c.py": frozenset({1}),
    }

    assert untested_lines(lines, report) == {"a.py": [6, 8]}
    assert untested_lines({}, report) == {}


class Judged:
    """A check over ``p.go``, whose lines 4 to 8 the attempt wrote, with a scripted coverage."""

    def __init__(
        self,
        monkeypatch: pytest.MonkeyPatch,
        report: CoverageReport | Undecided,
        *,
        files: tuple[str, ...] = ("p.go",),
        language: str = "go",
    ) -> None:
        self.measured = 0

        async def coverage(*args: object) -> CoverageReport:
            self.measured += 1
            if isinstance(report, Undecided):
                raise report
            return report

        monkeypatch.setattr("forja.checks.coverage_gate.run_coverage", coverage)
        self.check = CoverageCheck(
            None,  # type: ignore[arg-type]
            None,  # type: ignore[arg-type]
            Path("."),
            Changes((), 5, patch("p.go", 4, 5), ()),
            files,
            language,
        )

    def result(self) -> GateResult:
        return asyncio.run(self.check.evaluate(DATA))

    def protects(self, lines: frozenset[int]) -> bool:
        return asyncio.run(self.check.protects(DATA, {"p.go": lines}))


def test_a_changed_line_no_test_runs_reproves_with_a_finding_for_the_test_author(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    result = Judged(monkeypatch, CoverageReport({"p.go": SEEN})).result()

    assert isinstance(result, Rejected)
    assert [(f.target, f.kind) for f in result.findings] == [
        ("p.go:6", FindingKind.UNTESTED_LINE),
        ("p.go:8", FindingKind.UNTESTED_LINE),
    ]
    assert result.findings[0].message == "no test runs this new line; a test for it is needed"
    assert result.findings[0].measured is None and result.findings[0].limit is None


def test_when_a_test_runs_every_changed_line_the_attempt_is_approved(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    every = FileCoverage(covered=frozenset({4, 5, 6, 8}), missed=frozenset({30}))

    # line 30 has no test and the attempt did not write it
    assert Judged(monkeypatch, CoverageReport({"p.go": every})).result() == Approved()


def test_a_file_the_report_never_saw_is_not_judged_here(monkeypatch: pytest.MonkeyPatch) -> None:
    assert Judged(monkeypatch, CoverageReport({})).result() == Approved()


@pytest.mark.parametrize(
    ("files", "language"),
    [
        ((), "go"),  # the attempt changed no production file
        (("p.go",), "python"),  # nor one of the language of this project
    ],
)
def test_without_a_changed_line_of_the_project_the_coverage_is_not_measured(
    monkeypatch: pytest.MonkeyPatch, files: tuple[str, ...], language: str
) -> None:
    judged = Judged(monkeypatch, CoverageReport({"p.go": SEEN}), files=files, language=language)

    assert judged.result() == Approved()
    assert judged.measured == 0


@pytest.mark.parametrize(
    "answer",
    [
        Inconclusive(reason=InconclusiveReason.TOOL_FAILED, detail="coverage: it ended with 2"),
        NotApplicable(missing_capability="coverage"),
    ],
)
def test_a_coverage_that_cannot_be_measured_is_the_answer_of_the_check(
    monkeypatch: pytest.MonkeyPatch, answer: Inconclusive | NotApplicable
) -> None:
    judged = Judged(monkeypatch, Undecided(answer))

    assert judged.result() == answer
    with pytest.raises(Undecided):
        judged.protects(frozenset({4}))


def test_the_planner_is_told_whether_a_test_runs_every_line_it_asks_about(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    judged = Judged(monkeypatch, CoverageReport({"p.go": SEEN}))

    assert judged.protects(frozenset({4, 5, 7})) is True
    assert judged.protects(frozenset({4, 30})) is False
    assert Judged(monkeypatch, CoverageReport({})).protects(frozenset({4})) is True


def test_a_check_is_not_changed_after_it_is_made(monkeypatch: pytest.MonkeyPatch) -> None:
    check = Judged(monkeypatch, CoverageReport({})).check

    with pytest.raises(dataclasses.FrozenInstanceError):
        check.share = CoverageShare()  # type: ignore[misc]


def test_a_coverage_that_could_not_be_measured_is_not_measured_again_for_the_next_check(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The coverage check, the mutation and the CRAP share one measurement of an attempt, also
    when it fails: the tests do not run once more for each of them."""
    failed = Inconclusive(reason=InconclusiveReason.TOOL_FAILED, detail="coverage: it ended with 2")
    runs = []

    async def measure(*args: object) -> CoverageReport:
        runs.append(args)
        raise Undecided(failed)

    monkeypatch.setattr("forja.checks.coverage._measure", measure)
    share = CoverageShare()

    for _ in range(2):
        with pytest.raises(Undecided) as stop:
            asyncio.run(run_coverage(None, None, Path("."), DATA, share))  # type: ignore[arg-type]
        assert stop.value.result == failed
    assert len(runs) == 1
    # without a share nothing is kept, and each call measures
    with pytest.raises(Undecided):
        asyncio.run(run_coverage(None, None, Path("."), DATA))  # type: ignore[arg-type]
    assert len(runs) == 2
