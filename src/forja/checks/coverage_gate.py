"""Gate 7 (the coverage part): does a test run every line the attempt wrote?

By the method Google describes ("State of Mutation Testing at Google"), only a line of the diff
that a test runs gets a mutant, and the coverage of the diff is shown apart from the mutants. So
the line with no test is held here, and the mutation check, which comes after this one, changes
only what has a test.

The rule is one line at a time, with no percentage: a line the attempt added, that the coverage
report has as executable and that no test ran, reproves, in arid code or not, every time. The
finding goes to the test author, who writes the test that is missing.

A file the report does not bring (no test loads it) is not judged here: nothing in the report
says which of its lines have code. Until the report of each language brings every production
file, the mutation check still says it of such a file (``forja.checks.mutation``).
"""

from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path

from forja.checks.base import decided, rejected
from forja.checks.changes import Changes
from forja.checks.coverage import CoverageShare, run_coverage
from forja.checks.mutation import changed_lines, of_language
from forja.checks.tooling import Tools
from forja.core.adapters import LanguageAdapter
from forja.core.gates import Approved, Finding, FindingKind, GateInput, GateResult
from forja.core.reports.models import CoverageReport


def untested_lines(
    lines: Mapping[str, frozenset[int]], coverage: CoverageReport
) -> dict[str, list[int]]:
    """The lines of ``lines`` the report has as executable and no test ran, by file. A file the
    report never saw has none here: the report says nothing of its lines."""
    found: dict[str, list[int]] = {}
    for path, wanted in sorted(lines.items()):
        seen = coverage.of(path)
        missed = sorted(wanted & seen.missed) if seen is not None else []
        if missed:
            found[path] = missed
    return found


@dataclass(frozen=True)
class CoverageCheck:
    tools: Tools
    adapter: LanguageAdapter
    worktree: Path
    changes: Changes
    files: tuple[str, ...]  # production files the attempt changed
    language: str
    id: str = "coverage"
    gate: int = 7
    requires: frozenset[str] = frozenset({"coverage"})
    # the coverage of the attempt, measured once for this check, the mutation and the CRAP
    share: CoverageShare | None = None

    async def evaluate(self, data: GateInput) -> GateResult:
        return await decided(self._judge(data))

    async def _judge(self, data: GateInput) -> GateResult:
        lines = changed_lines(self.changes, of_language(self.language, self.files))
        if not lines:
            return Approved()
        untested = await self._untested(data, lines)
        if not untested:
            return Approved()
        return rejected(
            [
                Finding(
                    message="no test runs this new line; a test for it is needed",
                    target=f"{path}:{number}",
                    kind=FindingKind.UNTESTED_LINE,
                )
                for path, numbers in untested.items()
                for number in numbers
            ]
        )

    async def _untested(
        self, data: GateInput, lines: Mapping[str, frozenset[int]]
    ) -> dict[str, list[int]]:
        coverage = await run_coverage(self.tools, self.adapter, self.worktree, data, self.share)
        return untested_lines(lines, coverage)

    async def protects(self, data: GateInput, lines: Mapping[str, frozenset[int]]) -> bool:
        """Whether a test runs every one of ``lines`` that the report has as executable, as the
        gate asks of the lines an attempt adds. The planner asks it of code nobody changed yet.
        Raises ``Undecided`` where the gate is inconclusive."""
        return not await self._untested(data, lines)
