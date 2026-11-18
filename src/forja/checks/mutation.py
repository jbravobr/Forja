"""Gate 7 (the mutation part): do the tests notice a change to the lines the attempt wrote?

Every language is judged by the method Google describes ("State of Mutation Testing at Google"
and "Mutation Testing", Google Testing Blog): only the lines the attempt added or modified, that
a test runs and that are not arid; one mutant for a line and seven for a file; and no score. A
mutant that lives is a finding. The attempt goes back to the test author with the findings once
(``charged`` says it already did); what still lives after that is approved and noted for the
summary, because a mutant no test can kill would otherwise stop the task for ever. A new line no
test runs is another matter, and not of this check: the coverage check holds it, before this one
(``forja.checks.coverage_gate``), and no mutant is made on it. Only what has a test is mutated.

Who makes and runs the mutants changes with the language. In Go it is the engine of the Forja
(``ON_THE_ENGINE``, ``forja.mutation``): coverage says which lines a test runs, and each mutant
is judged by the test command of the adapter. Where the adapter has a smaller command for the
file of a mutant (the package of the file), that one judges the mutant first; the whole command
judges whoever survives it, because the coverage that says a test runs the line is measured over
every package. Where the policy asks for it (``limits.line_tests``), a mutant is judged first by
the tests that run its lines: one at a time, the one that killed the same mutant the last time
ahead of the others, stopping at the first that fails. Those tests have to pass by themselves on
the unchanged copy before they judge anybody; if they do not, the whole command judges the
mutant. Killed by them, the mutant is killed. One that survives them is judged by the whole
command before it counts, so no verdict depends on the choice. Which test killed each mutant is
kept from one attempt to the next, and serves that order and nothing else: every mutant is run
every time.

In every other language a tool makes and runs the mutants by itself (StrykerJS, PIT,
Stryker.NET), and the engine makes none: the tool is handed the lines of the attempt, in a copy
of the worktree, and the same method judges what it reports (``forja.mutation.tool``). Without
the tool the gate is inconclusive: nothing else runs those mutants.

One tool is told which mutants to run (cosmic-ray, in a Python project): it lists the ones it
can make, the method chooses among them as it does where the Forja makes the mutants, and only
the chosen ones run (``forja.checks.mutation_tool.run_chosen``).

One case of the line with no test is still judged here, until the coverage report of each
language brings every production file: the file the report never saw (no test loads it), of which
the coverage check can say nothing. Which new line of it has code a test should run is said by
whoever makes the mutants: the rules of the engine, in Go, and the tool, in the other languages
(a line it can make a mutant on, that no test kills). Such a line reproves every time, before any
mutant counts.
"""

import asyncio
import contextlib
import itertools
import json
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import ClassVar

from forja.checks.base import Undecided, decided, rejected
from forja.checks.changes import Changes, added_lines
from forja.checks.coverage import CoverageShare, run_coverage, run_line_tests
from forja.checks.mutation_tool import lists_mutants, run_chosen, run_tool, tool_of
from forja.checks.structure import dialect_of
from forja.checks.tooling import Tools
from forja.core.adapters import (
    LanguageAdapter,
    NotSupported,
    Operation,
    OperationRequest,
    Parsed,
    ToolOutput,
    build_spec,
)
from forja.core.adapters.scoped import ScopedAdapter
from forja.core.atomic import atomic_write_bytes
from forja.core.gates import (
    Approved,
    Finding,
    FindingKind,
    GateInput,
    GateResult,
    Inconclusive,
)
from forja.core.gates.models import InconclusiveReason
from forja.core.process import Outcome, ProcessIdentity, ProcessRunner
from forja.core.reports.models import CoverageReport, MutantStatus, MutationReport, ToolMutant
from forja.mutation.apply import apply_site
from forja.mutation.choice import choose
from forja.mutation.executor import (
    BaselineFailed,
    Mutant,
    TestsDidNotRun,
    TestVerdict,
    run_mutants,
    scratch_directory,
)
from forja.mutation.model import Site
from forja.mutation.sites import discover, productive
from forja.mutation.tool import ALIVE, chosen, makeable, shown, unreached

# The languages whose mutants the engine of the Forja makes and runs. In every other one a tool
# of the language does it.
ON_THE_ENGINE = frozenset({"go"})
BASELINE_TIMEOUT = 600.0
SCRIPT = frozenset({"javascript", "typescript"})  # one family: the same tool and the same rules


def of_language(language: str, files: tuple[str, ...]) -> tuple[str, ...]:
    """The files of ``files`` that the mutation rules of ``language`` can change."""
    found = []
    for file in files:
        dialect = dialect_of(file)
        if dialect is None:
            continue
        same = dialect.language == language or {dialect.language, language} <= SCRIPT
        if same:
            found.append(file)
    return tuple(found)


def worker_count(data: GateInput) -> int | None:
    limits = data.values.get("limits")
    value = limits.get("workers") if isinstance(limits, dict) else None
    ok = isinstance(value, int) and not isinstance(value, bool) and value > 0
    return value if ok and isinstance(value, int) else None


def line_tests_first(data: GateInput) -> bool:
    """Whether a mutant is judged first by the tests of its lines. Off unless the policy asks
    for it (``limits.line_tests`` of one or more): measured on projects of quick tests, the
    choice cost more time than it saved in every stack but one."""
    limits = data.values.get("limits")
    value = limits.get("line_tests") if isinstance(limits, dict) else None
    return isinstance(value, int) and not isinstance(value, bool) and value > 0


def changed_lines(changes: Changes, files: tuple[str, ...]) -> dict[str, frozenset[int]]:
    """The lines of ``files`` the attempt added, by file."""
    found: dict[str, set[int]] = {}
    for line in added_lines(changes.patch):
        if line.path in files and line.number is not None:
            found.setdefault(line.path, set()).add(line.number)
    return {path: frozenset(numbers) for path, numbers in found.items()}


def build_mutants(
    worktree: Path, lines: Mapping[str, frozenset[int]], coverage: CoverageReport
) -> list[Mutant]:
    """One mutant per place on a changed line where the rules of the engine allow a change, arid
    or not, each one saying whether a test runs it. It is what says which lines of a file the
    coverage never saw have code a test should run. A file the rules cannot read stops the
    measurement (``Undecided``): no mutant of it would otherwise look like every mutant killed."""
    mutants: list[Mutant] = []
    for path, wanted in sorted(lines.items()):
        try:
            source = (worktree / path).read_text(encoding="utf-8")
            sites = discover(source, path)
        except (OSError, SyntaxError, ValueError) as error:
            raise _unreadable(path, error) from None
        for site in sites:
            if site.line not in wanted:
                continue
            covered = any(coverage.is_covered(path, line) for line in site.lines)
            mutants.append(_mutant(path, source, site, covered))
    return mutants


def _unreadable(path: str, error: Exception) -> Undecided:
    # the build gate has already passed: the file is good and the rules cannot read it,
    # so nothing is known about its new lines, which is not the same as their being tested
    return Undecided(
        Inconclusive(
            reason=InconclusiveReason.UNSUPPORTED_CONSTRUCT,
            detail=f"mutation: the rules cannot read {path} ({error})",
        )
    )


def _mutant(path: str, source: str, site: Site, covered: bool) -> Mutant:
    return Mutant(
        path,
        site.line,
        site.description,
        site.function,
        apply_site(source, site).encode("utf-8"),
        covered,
        id=mutant_id(path, site),
        lines=site.lines,
    )


def chosen_mutants(
    worktree: Path, lines: Mapping[str, frozenset[int]], coverage: CoverageReport, seed: str
) -> list[Mutant]:
    """The mutants of Google's method: of the places on a changed line that a test runs and that
    are in no arid node, one for each line and seven for each file, drawn with ``seed``. A file
    the rules cannot read stops the measurement, as in ``build_mutants``."""
    mutants: list[Mutant] = []
    for path, wanted in sorted(lines.items()):
        try:
            source = (worktree / path).read_text(encoding="utf-8")
            sites = productive(source, path)
        except (OSError, SyntaxError, ValueError) as error:
            raise _unreadable(path, error) from None
        candidates = [
            site
            for site in sites
            if site.line in wanted and any(coverage.is_covered(path, line) for line in site.lines)
        ]
        mutants += [
            _mutant(path, source, site, True) for site in choose(candidates, source, path, seed)
        ]
    return mutants


def mutant_id(path: str, site: Site) -> str:
    """What names a mutant from one attempt to the next: the file, the function, where the token
    is and the change."""
    return json.dumps(
        [path, site.function, site.start, site.end, site.original, site.mutant],
        separators=(",", ":"),
    )


HISTORY_VERSION = 1


def load_killers(path: Path | None) -> dict[str, str]:
    """The test that killed each mutant the last time, by the id of the mutant. A file that is
    not there, or cannot be read, is no history: it only orders the tests."""
    if path is None:
        return {}
    try:
        document = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError, RecursionError):
        return {}
    killers = document.get("killers") if isinstance(document, dict) else None
    if not isinstance(killers, dict) or document.get("version") != HISTORY_VERSION:
        return {}
    return {
        mutant: test
        for mutant, test in killers.items()
        if isinstance(mutant, str) and isinstance(test, str) and test
    }


def save_killers(path: Path | None, killers: Mapping[str, str]) -> None:
    if path is None:
        return
    document = {"version": HISTORY_VERSION, "killers": dict(sorted(killers.items()))}
    # unwritten, the next attempt runs the tests in the order of their ids, and nothing else changes
    with contextlib.suppress(OSError):
        atomic_write_bytes(path, json.dumps(document, indent=1).encode("utf-8"))


def with_a_test(
    lines: Mapping[str, frozenset[int]], coverage: CoverageReport
) -> dict[str, frozenset[int]]:
    """``lines`` without the ones the coverage report says no test ran: only what has a test is
    mutated, and those are of the coverage check. A file the report never saw keeps its lines:
    whoever makes the mutants says which of them a test reaches."""
    found: dict[str, frozenset[int]] = {}
    for path, wanted in lines.items():
        seen = coverage.of(path)
        left = wanted if seen is None else wanted - seen.missed
        if left:
            found[path] = left
    return found


def untested_lines(mutants: list[Mutant], coverage: CoverageReport) -> dict[str, list[int]]:
    """Added lines no test runs, of the files the coverage report never saw: the ones the rules
    of the engine can change."""
    found: dict[str, set[int]] = {}
    for mutant in mutants:
        if not mutant.covered and coverage.of(mutant.file) is None:
            found.setdefault(mutant.file, set()).add(mutant.line)
    return {path: sorted(numbers) for path, numbers in sorted(found.items())}


class _Quiet:
    """Thousands of mutant runs are not events anyone reads."""

    def intent(self, operation_id: str, details: Mapping[str, object]) -> None:
        pass

    def started(self, operation_id: str, identity: ProcessIdentity) -> None:
        pass

    def progress(self, operation_id: str, channel: str, line: str) -> None:
        pass

    def effect(self, operation_id: str, details: Mapping[str, object]) -> None:
        pass


FAILED = ("failed", "error")


@dataclass
class Killer:
    """The test that failed in the last run of a runner made for one mutant, when it is known."""

    test: str | None = None


def failed_test(adapter: LanguageAdapter, output: ToolOutput, asked: tuple[str, ...]) -> str | None:
    """The first of the tests ``asked`` for that the output of their run shows as failed, or
    ``None`` when it shows none of them (the code did not build, the output cannot be read).

    The ids the tests were asked by are those of the project, so the output is read by the
    adapter of the project itself."""
    inner = adapter.inner if isinstance(adapter, ScopedAdapter) else adapter
    parsed = inner.parse(Operation.TEST, output)
    if not isinstance(parsed, Parsed):
        return None
    failed = {
        draft.target.id
        for draft in parsed.drafts
        if draft.measurement == "test.outcome" and draft.value in FAILED
    }
    return next((test for test in asked if test in failed), None)


@dataclass(frozen=True, eq=False)
class AdapterRunner:
    """Runs the adapter's test command in a copy of the repository: the whole one, with
    ``mutated`` the one the adapter has for a mutant of that file, or with ``tests`` those tests
    and no other. A runner with ``tests`` is made for one mutant, and leaves in ``killer`` the
    test that failed.

    The executor keeps one baseline for the runners that are equal. Two are equal when they ask
    the same adapter for the same thing, so the mutants of a file that the same tests judge, in
    the same order, share the baseline though each has its runner."""

    __test__: ClassVar[bool] = False  # not a test class, whatever its name says to pytest

    adapter: LanguageAdapter
    host_env: Mapping[str, str]
    logs: Path
    ids: "itertools.count[int]" = field(default_factory=itertools.count)
    mutated: str | None = None
    tests: tuple[str, ...] = ()
    killer: Killer = field(default_factory=Killer)

    def _asked(self) -> tuple[int, str | None, tuple[str, ...]]:
        return (id(self.adapter), self.mutated, self.tests)

    def __eq__(self, other: object) -> bool:
        return isinstance(other, AdapterRunner) and self._asked() == other._asked()

    def __hash__(self) -> int:
        return hash(self._asked())

    def command(self, root: Path) -> tuple[str, ...] | None:
        """What would run in ``root``; ``None`` when the adapter cannot plan it."""
        plan = self.adapter.plan(Operation.TEST, self._request(root))
        return None if isinstance(plan, NotSupported) else plan.argv

    def _request(self, root: Path) -> OperationRequest:
        return OperationRequest(root=root, rerun=True, mutated=self.mutated, tests=self.tests)

    async def __call__(self, root: Path, timeout: float | None) -> TestVerdict:
        plan = self.adapter.plan(Operation.TEST, self._request(root))
        if isinstance(plan, NotSupported):
            raise TestsDidNotRun(plan.reason)
        # a stale bytecode file could run the original code in place of the mutant
        env = {**plan.env_set, "PYTHONDONTWRITEBYTECODE": "1"}
        # the baseline and every mutant yield to the rest of the machine: a run of mutants
        # takes every processor for minutes, and nobody waits on one of them at the keyboard
        spec = build_spec(
            replace(plan, env_set=env), self.host_env, timeout=timeout, low_priority=True
        )
        number = next(self.ids)
        log = self.logs / f"mutant-{number}.log"
        self.logs.mkdir(parents=True, exist_ok=True)
        try:
            result = await ProcessRunner(_Quiet()).run(f"mutant:{number}", spec, log)
            failed = result.outcome is Outcome.EXITED and result.exit_code != 0
            if self.tests:
                output = ToolOutput(result.exit_code, log, plan.cwd)
                found = failed_test(self.adapter, output, self.tests) if failed else None
                self.killer.test = found
        finally:
            log.unlink(missing_ok=True)
        if result.outcome is Outcome.TIMED_OUT:
            return TestVerdict.TIMED_OUT
        if result.outcome is not Outcome.EXITED:
            raise TestsDidNotRun(result.outcome.value)
        return TestVerdict.FAILED if failed else TestVerdict.PASSED


def in_order(tests: frozenset[str], killer: str | None) -> tuple[str, ...]:
    """``tests`` in the order they are asked to run: the one that killed the mutant the last
    time ahead, the others by their ids, so the same request gives the same command."""
    ahead = (killer,) if killer is not None and killer in tests else ()
    return (*ahead, *sorted(tests - set(ahead)))


def _by_its_tests(
    runner: AdapterRunner,
    worktree: Path,
    mutant: Mutant,
    coverage: CoverageReport,
    killers: Mapping[str, str],
    whole: tuple[str, ...] | None,
) -> Mutant | None:
    """``mutant`` judged first by the tests that run its lines; ``None`` where the report names
    no test for them, or the adapter cannot run only those (it has no such filter, or they are
    too many for one command)."""
    tests = coverage.tests_of(mutant.file, mutant.lines) if mutant.covered else frozenset()
    # the ids come from a report of the project and go into a command line and its environment:
    # one with a control character in it (a line break, a NUL) is not handed to any tool
    if not tests or any(ord(character) < 32 for test in tests for character in test):
        return None
    asked = in_order(tests, killers.get(mutant.id))
    aimed = replace(runner, mutated=mutant.file, tests=asked, killer=Killer())
    command = aimed.command(worktree)
    if command is None or command == whole:
        return None
    return replace(mutant, first=aimed)


def judged_first(
    runner: AdapterRunner,
    worktree: Path,
    mutants: list[Mutant],
    coverage: CoverageReport | None = None,
    killers: Mapping[str, str] | None = None,
) -> list[Mutant]:
    """``mutants``, each with the runner that judges it first, where there is one.

    With a ``coverage`` that names the tests of the lines of a mutant, and an adapter that can
    run only those, they judge it first, in the order of ``in_order``, each mutant with a runner
    of its own (equal runners share the baseline). Any other mutant gets the runner of the
    smaller command the adapter has for its file, where it has one: mutants whose files get the
    same command share the runner, and with it the baseline. A mutant whose file gets the whole
    command is left as it is."""
    whole = runner.command(worktree)
    smaller: dict[tuple[str, ...], AdapterRunner] = {}
    found = []
    for mutant in mutants:
        by_tests = (
            None
            if coverage is None
            else _by_its_tests(runner, worktree, mutant, coverage, killers or {}, whole)
        )
        if by_tests is not None:
            found.append(by_tests)
            continue
        aimed = replace(runner, mutated=mutant.file)
        command = aimed.command(worktree)
        if command is None or command == whole:
            found.append(mutant)
        else:
            found.append(replace(mutant, first=smaller.setdefault(command, aimed)))
    return found


def killers_of(mutants: list[Mutant]) -> dict[str, str]:
    """After the run, the test that killed each mutant judged first by the tests of its lines."""
    found = {}
    for mutant in mutants:
        first = mutant.first
        if isinstance(first, AdapterRunner) and first.tests and first.killer.test is not None:
            found[mutant.id] = first.killer.test
    return found


def _failed(detail: str) -> Undecided:
    return Undecided(Inconclusive(reason=InconclusiveReason.TOOL_FAILED, detail=detail))


class Untested(Exception):
    """New lines of a file the coverage never saw, that the tool of the language can make a mutant
    on, and none that a test kills: no test runs them, which is not the same as a mutant that
    lives in code the tests reach."""

    def __init__(self, lines: Mapping[str, list[int]]) -> None:
        super().__init__(f"no test runs new lines of {', '.join(sorted(lines))}")
        self.lines = dict(lines)


def _stop_at_untested(lines: Mapping[str, list[int]]) -> None:
    found = {path: numbers for path, numbers in sorted(lines.items()) if numbers}
    if found:
        raise Untested(found)


def _live(path: str, line: int, status: MutantStatus, change: str) -> Finding:
    """The finding of a mutant the tests let live."""
    return Finding(
        message=f"change not noticed ({status.value}): {change}",
        target=f"{path}:{line}",
        kind=FindingKind.LIVE_MUTANT,
    )


@dataclass(frozen=True)
class MutationCheck:
    tools: Tools
    adapter: LanguageAdapter
    worktree: Path
    changes: Changes
    files: tuple[str, ...]  # production files the attempt changed
    host_env: Mapping[str, str]
    language: str = "python"
    id: str = "mutation"
    gate: int = 7
    requires: frozenset[str] = frozenset({"coverage"})
    share: CoverageShare | None = None
    # where the test that killed each mutant is kept from one attempt to the next; ``None`` keeps
    # none
    history: Path | None = None
    # what the choice of the mutants is drawn from: the same for every judgment of a run, so the
    # same line gets the same mutant
    seed: str = ""
    # the mutants that live were already handed to the test author of this task once: the ones
    # that still live are noted and stop nothing
    charged: bool = False

    async def evaluate(self, data: GateInput) -> GateResult:
        return await decided(self._judge(data))

    async def _judge(self, data: GateInput) -> GateResult:
        """Google's method: of the new lines a test runs, one mutant for a line and seven for a
        file, and each one that lives is a finding, with no score. A new line no test runs, in a
        file the coverage report never saw, reproves before that."""
        lines = changed_lines(self.changes, of_language(self.language, self.files))
        if not lines:
            return Approved()
        share = self._share()
        coverage = await run_coverage(self.tools, self.adapter, self.worktree, data, share)
        lines = with_a_test(lines, coverage)
        if not lines:
            return Approved()
        tool = self._tool()
        untested = self._untested(lines, coverage, tool)
        if untested:
            return self._unprotected(untested)
        try:
            alive = await self._alive(data, lines, coverage, share, tool)
        except Untested as found:
            return self._unprotected(found.lines)
        if not alive:
            return Approved()
        return Approved(notes=tuple(alive)) if self.charged else rejected(alive)

    def _tool(self) -> str | None:
        """The tool that makes and runs the mutants of the project, or ``None`` where the engine
        of the Forja does. A project of another language that no tool serves leaves the gate
        inconclusive (``Undecided``): nothing makes its mutants."""
        tool = tool_of(self.adapter, self.worktree)
        if tool is None and self.language not in ON_THE_ENGINE:
            raise _failed(f"mutation: nothing makes the mutants of this {self.language} project")
        return tool

    def _untested(
        self, lines: Mapping[str, frozenset[int]], coverage: CoverageReport, tool: str | None
    ) -> dict[str, list[int]]:
        """The lines of ``lines`` no test runs, in the files the coverage report never saw, as
        far as it is known before any mutant: where the engine makes the mutants, the ones the
        rules can change. With a ``tool``, it is the tool that says it of such a file, once it
        ran (``Untested``)."""
        if tool is not None:
            return {}
        unseen = {path: wanted for path, wanted in lines.items() if coverage.of(path) is None}
        return untested_lines(build_mutants(self.worktree, unseen, coverage), coverage)

    async def _alive(
        self,
        data: GateInput,
        lines: Mapping[str, frozenset[int]],
        coverage: CoverageReport,
        share: CoverageShare,
        tool: str | None = None,
    ) -> list[Finding]:
        """A finding for each chosen mutant of ``lines`` the tests let live. Raises ``Untested``
        when a tool shows that no test runs lines of a file the coverage never saw."""
        if tool is not None and lists_mutants(self.adapter):
            return await self._alive_of_the_chosen(data, lines, coverage, tool)
        if tool is not None:
            return await self._alive_by_the_tool(data, lines, coverage, tool)
        mutants = chosen_mutants(self.worktree, lines, coverage, self.seed)
        if not mutants:
            return []
        report = await self._run(data, mutants, share)
        return [
            _live(m.file, m.line, m.status, m.change)
            for m in report.with_status(MutantStatus.SURVIVED)
        ]

    async def _alive_by_the_tool(
        self,
        data: GateInput,
        lines: Mapping[str, frozenset[int]],
        coverage: CoverageReport,
        tool: str,
    ) -> list[Finding]:
        """The same, where ``tool`` makes and runs the mutants: every one it can make on ``lines``
        runs, and of the ones that live the method shows one for a line and seven for a file."""
        report_format, mutants = await run_tool(
            self.tools, self.adapter, self.worktree, lines, tool, worker_count(data)
        )
        found: list[Finding] = []
        blind: dict[str, list[int]] = {}
        for path, wanted in sorted(lines.items()):
            of_file = [m for m in mutants if m.file == path and m.line in wanted]
            try:
                source = (self.worktree / path).read_text(encoding="utf-8")
                if coverage.of(path) is None:
                    blind[path] = sorted(unreached(of_file, source, path, report_format))
                chosen = shown(of_file, source, path, self.seed, report_format)
            except (OSError, SyntaxError, ValueError) as error:
                raise _unreadable(path, error) from None
            found += [_live(path, site.line, status, site.description) for site, status in chosen]
        _stop_at_untested(blind)
        return found

    async def _alive_of_the_chosen(
        self,
        data: GateInput,
        lines: Mapping[str, frozenset[int]],
        coverage: CoverageReport,
        tool: str,
    ) -> list[Finding]:
        """The same, where ``tool`` lists the mutants it can make and runs the ones it is told
        to: the method chooses one for a line and seven for a file among the ones listed on
        ``lines``, and only those run. None runs when the list shows a line no test runs."""
        places: dict[str, tuple[str, Site]] = {}
        blind: dict[str, list[int]] = {}

        def choose(listed: Sequence[ToolMutant]) -> list[str]:
            for path, wanted in sorted(lines.items()):
                of_file = [m for m in listed if m.file == path and m.line in wanted]
                try:
                    source = (self.worktree / path).read_text(encoding="utf-8")
                    if coverage.of(path) is None:
                        blind[path] = sorted(makeable(of_file, source, path))
                    picked = chosen(of_file, source, path, self.seed)
                except (OSError, SyntaxError, ValueError) as error:
                    raise _unreadable(path, error) from None
                places.update({name: (path, site) for site, name in picked})
            return [] if any(blind.values()) else list(places)

        judged = await run_chosen(
            self.tools,
            self.adapter,
            self.worktree,
            lines,
            tool,
            choose,
            lambda logs: AdapterRunner(self.adapter, self.host_env, logs),
            worker_count(data),
        )
        _stop_at_untested(blind)
        found = []
        for mutant in judged:
            path, site = places[mutant.id]
            if mutant.status in ALIVE:
                found.append(_live(path, site.line, mutant.status, site.description))
        return found

    def _share(self) -> CoverageShare:
        """Where the coverage of this judgment is kept: the one shared with the other checks, or
        one of its own, so the tests are not measured again to learn the tests of each line."""
        return self.share if self.share is not None else CoverageShare()

    async def _named(
        self, data: GateInput, mutants: list[Mutant], share: CoverageShare
    ) -> CoverageReport | None:
        """The coverage that names the tests of each line, measured only when the policy asks for
        the tests of the line first and a mutant will run; ``None`` otherwise."""
        if not line_tests_first(data) or not any(mutant.covered for mutant in mutants):
            return None
        return await run_line_tests(self.tools, self.adapter, self.worktree, data, share)

    async def protects(self, data: GateInput, lines: Mapping[str, frozenset[int]]) -> bool:
        """Whether the tests protect ``lines`` as the gate asks of the lines an attempt adds:
        none of the chosen mutants of the ones a test runs lives and, in a file the coverage
        report never saw, a test reaches every one of them. The planner asks it of code nobody
        changed yet, together with the coverage check. Raises ``Undecided`` where the gate is
        inconclusive."""
        share = self._share()
        coverage = await run_coverage(self.tools, self.adapter, self.worktree, data, share)
        lines = with_a_test(lines, coverage)
        if not lines:
            return True
        tool = self._tool()
        if self._untested(lines, coverage, tool):
            return False
        try:
            return not await self._alive(data, lines, coverage, share, tool)
        except Untested:
            return False

    async def _run(
        self, data: GateInput, mutants: list[Mutant], share: CoverageShare
    ) -> MutationReport:
        named = await self._named(data, mutants, share)
        killers = load_killers(self.history)
        with scratch_directory() as d:
            runner = AdapterRunner(self.adapter, self.host_env, Path(d) / "logs")
            judged = judged_first(runner, self.worktree, mutants, named, killers)
            try:
                report, _ = await run_mutants(
                    self.worktree,
                    Path(d) / "copies",
                    judged,
                    runner,
                    workers=worker_count(data),
                    baseline_timeout=BASELINE_TIMEOUT,
                )
            except BaselineFailed:
                raise _failed("mutation: the tests do not pass on the unchanged copy") from None
            except TestsDidNotRun as error:
                raise _failed(f"mutation: the tests could not run ({error})") from None
            found = killers_of(judged)
            if found:
                await asyncio.to_thread(save_killers, self.history, {**killers, **found})
            return report

    def _unprotected(self, untested: Mapping[str, list[int]]) -> GateResult:
        """Without a test there is nothing to mutate against: the test author must write one."""
        return rejected(
            [
                Finding(
                    message="no test runs this new line; a test for it is needed before mutation",
                    target=f"{path}:{number}",
                    kind=FindingKind.UNTESTED_LINE,
                )
                for path, numbers in untested.items()
                for number in numbers
            ]
        )
