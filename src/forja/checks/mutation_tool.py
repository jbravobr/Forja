"""Runs the mutation tool of a language and reads what it reports.

The tool gets a copy of the worktree, made here and thrown away: whatever it writes, and whatever
it does to the files while it runs, never reaches the worktree or the repository of the user. It
is told the lines of the attempt and makes its mutants inside them. One process runs them all, at
the lowest priority, as every run of mutants.
"""

import asyncio
import os
from collections.abc import Mapping
from pathlib import Path

from forja.checks.base import Undecided
from forja.checks.tooling import Tools
from forja.core.adapters import LanguageAdapter, NotSupported, Operation, OperationRequest
from forja.core.adapters.scoped import ScopedAdapter
from forja.core.gates import Inconclusive
from forja.core.gates.models import InconclusiveReason
from forja.core.reports.formats import ReportFormat, ReportSpec
from forja.core.reports.models import ToolMutant
from forja.core.reports.readers import read_mutants
from forja.mutation.executor import copy_of, scratch_directory
from forja.mutation.tool import ranges

# The whole run of the tool: the tests once with no mutant, then every mutant. The tool has its
# own limit for each mutant; this one only ends a run that hangs.
TOOL_TIMEOUT = 3600.0


def _failed(detail: str) -> Undecided:
    return Undecided(Inconclusive(reason=InconclusiveReason.TOOL_FAILED, detail=detail))


def tool_of(adapter: LanguageAdapter, worktree: Path) -> str | None:
    """The name of the tool that makes and runs the mutants of the project the adapter serves,
    or ``None`` where the engine of the Forja runs them."""
    named = getattr(adapter, "mutation_tool", None)
    found = named(worktree) if callable(named) else None
    return found if isinstance(found, str) else None


def workers_for(asked: int | None, lines: Mapping[str, frozenset[int]]) -> int | None:
    """How many test runs the tool may have going at once: what the policy asks, and never more
    than there are lines to mutate. A tool starts every runner it is allowed before it knows how
    many mutants there are, and on a change of a few lines the start of the ones it does not
    need is most of the time it takes. ``None`` leaves the number to the tool: the policy asks
    for none and the lines are as many as the processors."""
    total = sum(len(numbers) for numbers in lines.values())
    processors = os.cpu_count()
    if asked is None and (processors is None or total >= processors):
        return None
    return max(1, total if asked is None else min(asked, total))


def _request(
    copy: Path, scratch: Path, lines: Mapping[str, frozenset[int]], workers: int | None
) -> OperationRequest:
    runs = tuple(
        (path, first, last)
        for path, numbers in sorted(lines.items())
        for first, last in ranges(numbers)
    )
    return OperationRequest(
        root=copy, lines=runs, scratch=scratch, workers=workers_for(workers, lines)
    )


def _read(adapter: LanguageAdapter, spec: ReportSpec, copy: Path) -> tuple[ToolMutant, ...]:
    """The mutants of the report the tool left in ``copy``, with the files named as the
    repository names them."""
    project = adapter if isinstance(adapter, ScopedAdapter) and adapter.base != "." else None
    root = project.directory(copy) if project else copy
    source_roots = (
        tuple(project.local(r) for r in spec.source_roots) if project else spec.source_roots
    )
    text = (copy / spec.path).read_text(encoding="utf-8")
    found = read_mutants(spec.format, text, root, source_roots)
    if project is None:
        return found
    return tuple(
        ToolMutant(
            project.repository(m.file),
            m.line,
            m.column,
            m.end_line,
            m.end_column,
            m.operator,
            m.replacement,
            m.status,
        )
        for m in found
    )


async def run_tool(
    tools: Tools,
    adapter: LanguageAdapter,
    worktree: Path,
    lines: Mapping[str, frozenset[int]],
    tool: str,
    workers: int | None = None,
) -> tuple[ReportFormat, tuple[ToolMutant, ...]]:
    """Every mutant the tool made on ``lines`` and what the tests did about each, with the format
    the report came in. Raises ``Undecided`` when the tool cannot run, does not end, ends in
    error or leaves a report that cannot be read: nothing is known of the lines then."""
    with scratch_directory() as d:
        copy, scratch = Path(d) / "copy", Path(d) / "scratch"
        await asyncio.to_thread(copy_of, worktree, copy)
        plan = adapter.plan(Operation.MUTATION, _request(copy, scratch, lines, workers))
        if isinstance(plan, NotSupported):
            raise _failed(f"mutation: {tool} cannot run ({plan.reason})")
        report = getattr(adapter, "report", None)
        spec = report(Operation.MUTATION) if callable(report) else None
        if not isinstance(spec, ReportSpec):
            raise _failed(f"mutation: {tool} writes no report the Forja reads")
        execution = await tools.run("mutation", plan, timeout=TOOL_TIMEOUT, low_priority=True)
        if not execution.finished:
            raise Undecided(execution.inconclusive("mutation"))
        if execution.result.exit_code != 0:
            raise _failed(f"mutation: {tool} ended with {execution.result.exit_code}")
        try:
            return spec.format, await asyncio.to_thread(_read, adapter, spec, copy)
        except (OSError, ValueError) as error:  # a report that is not text is a ``ValueError`` too
            raise _failed(f"mutation: the report of {tool} cannot be read ({error})") from None
