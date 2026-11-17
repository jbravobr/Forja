"""Runs the mutation tool of a language and reads what it reports.

The tool gets a copy of the worktree, made here and thrown away: whatever it writes, and whatever
it does to the files while it runs, never reaches the worktree or the repository of the user. It
is told the lines of the attempt and makes its mutants inside them. One process runs them all, at
the lowest priority, as every run of mutants.

A tool that cannot choose the tests of a mutant nor run two mutants at once (cosmic-ray) is run
another way (``run_chosen``). It lists the mutants it can make, whoever asks chooses the ones to
run, and it runs those and no other: once for each copy, each copy with its share of them, as
many copies at once as the policy allows. The time the tests of a mutant are given is measured
here, on the unchanged copy, as where the Forja runs the mutants itself.
"""

import asyncio
import dataclasses
import os
from collections.abc import Awaitable, Callable, Iterable, Mapping, Sequence
from pathlib import Path

from forja.checks.base import Undecided
from forja.checks.tooling import Tools
from forja.core.adapters import LanguageAdapter, NotSupported, Operation, OperationRequest
from forja.core.adapters.scoped import ScopedAdapter
from forja.core.gates import Inconclusive
from forja.core.gates.models import InconclusiveReason
from forja.core.reports.formats import ReportFormat, ReportSpec
from forja.core.reports.models import MutantStatus, ToolMutant
from forja.core.reports.readers import read_mutants
from forja.mutation.executor import (
    MIN_TIMEOUT,
    TIMEOUT_FACTOR,
    TestRunner,
    TestsDidNotRun,
    TestVerdict,
    copy_of,
    scratch_directory,
)
from forja.mutation.tool import ranges

# The whole run of the tool: the tests once with no mutant, then every mutant. The tool has its
# own limit for each mutant; this one only ends a run that hangs.
TOOL_TIMEOUT = 3600.0
# The tests on the unchanged copy, where the limit of each mutant is measured here.
BASELINE_TIMEOUT = 600.0


def _failed(detail: str) -> Undecided:
    return Undecided(Inconclusive(reason=InconclusiveReason.TOOL_FAILED, detail=detail))


def tool_of(adapter: LanguageAdapter, worktree: Path) -> str | None:
    """The name of the tool that makes and runs the mutants of the project the adapter serves,
    or ``None`` where the engine of the Forja runs them."""
    named = getattr(adapter, "mutation_tool", None)
    found = named(worktree) if callable(named) else None
    return found if isinstance(found, str) else None


def lists_mutants(adapter: LanguageAdapter) -> bool:
    """Whether the tool of the adapter lists the mutants it can make and runs the ones it is
    told to (``run_chosen``), instead of running every mutant of the lines (``run_tool``)."""
    return getattr(adapter, "lists_mutants", False) is True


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
    return tuple(dataclasses.replace(m, file=project.repository(m.file)) for m in found)


async def _step(
    tools: Tools, adapter: LanguageAdapter, tool: str, request: OperationRequest
) -> tuple[ReportFormat, tuple[ToolMutant, ...]]:
    """One run of the tool in the copy ``request.root``, and the mutants of the report it left
    there. Raises ``Undecided`` when the tool cannot run, does not end, ends in error or leaves
    a report that cannot be read."""
    plan = adapter.plan(Operation.MUTATION, request)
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
        return spec.format, await asyncio.to_thread(_read, adapter, spec, request.root)
    except (OSError, ValueError) as error:  # a report that is not text is a ``ValueError`` too
        raise _failed(f"mutation: the report of {tool} cannot be read ({error})") from None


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
        return await _step(tools, adapter, tool, _request(copy, scratch, lines, workers))


async def _limit(runner: TestRunner, copy: Path) -> float:
    """How long the tests of a mutant may take: ten times what they take on the unchanged copy
    ``copy``, where they have to pass, and never less than two seconds."""
    loop = asyncio.get_running_loop()
    started = loop.time()
    try:
        verdict = await runner(copy, BASELINE_TIMEOUT)
    except TestsDidNotRun as error:
        raise _failed(f"mutation: the tests could not run ({error})") from None
    if verdict is not TestVerdict.PASSED:
        raise _failed("mutation: the tests do not pass on the unchanged copy")
    return max(MIN_TIMEOUT, TIMEOUT_FACTOR * (loop.time() - started))


async def _all[T](jobs: Iterable[Awaitable[T]]) -> list[T]:
    """What each of ``jobs`` gives, once every one of them ran to its end, whatever happened in
    another; then the first failure is raised. The copies are removed together, and none while a
    copy is still being made or a tool still works in it."""
    done = await asyncio.gather(*jobs, return_exceptions=True)
    for result in done:
        if isinstance(result, BaseException):
            raise result
    return [result for result in done if not isinstance(result, BaseException)]


def _shares(names: Sequence[str], count: int) -> list[tuple[str, ...]]:
    """``names`` dealt out in ``count`` shares, one at a time: none of them empty while there
    are as many names as shares."""
    return [tuple(names[start::count]) for start in range(count)]


async def run_chosen(
    tools: Tools,
    adapter: LanguageAdapter,
    worktree: Path,
    lines: Mapping[str, frozenset[int]],
    tool: str,
    choose: Callable[[Sequence[ToolMutant]], Sequence[str]],
    runner: Callable[[Path], TestRunner],
    workers: int | None = None,
) -> tuple[ToolMutant, ...]:
    """What the tests did about the mutants ``choose`` picked among the ones the tool can make
    in the files of ``lines``, for a tool that lists its mutants and runs the ones it is told to.

    ``choose`` gets every mutant the tool listed and gives the names of the ones to run. With
    none, nothing else runs. ``runner`` makes, for a directory of logs, what runs the tests of
    the project in a copy: it is run once on the unchanged copy, and the time it takes sets the
    limit of each mutant. Then the tool runs once in each of as many copies as ``workers``
    allows (one for each processor, with no number asked), never more than there are mutants,
    each with its share of them.

    Raises ``Undecided`` as ``run_tool`` does, and also when the tests do not pass on the
    unchanged copy or when the tool gives no verdict on a mutant it was told to run."""
    with scratch_directory() as d:
        base = Path(d)
        first, scratch = base / "copy-0", base / "scratch"
        await asyncio.to_thread(copy_of, worktree, first)
        listing = _request(first, scratch, lines, None)
        _, listed = await _step(tools, adapter, tool, listing)
        names = list(dict.fromkeys(choose(listed)))
        if not names:
            return ()
        limit = await _limit(runner(base / "logs"), first)
        count = min(len(names), workers if workers is not None else os.cpu_count() or 1)
        copies = [first, *(base / f"copy-{number}" for number in range(1, count))]
        await _all(asyncio.to_thread(copy_of, worktree, copy) for copy in copies[1:])
        reports = await _all(
            _step(
                tools,
                adapter,
                tool,
                dataclasses.replace(listing, root=copies[at], mutants=share, timeout=limit),
            )
            for at, share in enumerate(_shares(names, count))
        )
        wanted = frozenset(names)
        judged = {
            m.id: m
            for _, mutants in reports
            for m in mutants
            if m.id in wanted and m.status is not MutantStatus.PENDING
        }
        if len(judged) != len(names):
            missing = len(names) - len(judged)
            raise _failed(
                f"mutation: {tool} gave no verdict on {missing} of the {len(names)} mutants "
                "it was told to run"
            )
        return tuple(judged[name] for name in names)
