"""The mutation gate of the Forja's own source, as one command whose answer is the exit code.

    scripts/mutate.py                   # the lines changed since HEAD, and the new files
    scripts/mutate.py --base main       # the lines changed since another commit
    scripts/mutate.py src/forja/checks/changes.py   # of those lines, the ones of this file
    scripts/mutate.py --max-workers 4   # at most four runs at once (default: one per processor)
    scripts/mutate.py --seed 5f2a       # the mutants a run with that seed chose

It judges the Forja as the Forja judges a Python project, by the method Google describes ("State
of Mutation Testing at Google" and "Mutation Testing", Google Testing Blog): only the lines the
change added or modified, that a test runs and that are not arid; one mutant for a line and
seven for a file; and no score. The mutants are made and run by cosmic-ray, the one the Forja
installs for itself (``forja instalar``), and chosen by the Forja's own code
(``forja.mutation.tool``): cosmic-ray lists the mutants of the changed files, the method chooses
among them, and cosmic-ray runs the chosen ones in copies of the project.

Which operator changes on a line, and which seven lines of a file get a mutant, is drawn from a
seed. Each run draws with a new one and prints it; ``--seed`` repeats a run, which is how to see
that a new test kills the mutant it was written for.

The choice of tests is the script's: cosmic-ray runs one test command for every mutant, and the
method asks for the tests that run the mutated line. They are found from a coverage run that
records which test ran each line, with the test files dealt into several runs that go at the
same time. The mutants that the same test files judge run together, in one copy. A mutant is
judged first by the test files that run its line; one that survives them is judged again by
every test file that runs its source file before it counts as alive, because coverage may name
the wrong test for a line.

Before any mutant, every test file that will judge one has to pass on an unchanged copy, over
several processes; the time that takes sets the limit of each mutant, and a mutant that goes
past it is killed. A mutant that lives fails the run unless ``mutation-suppressions.toml`` names
it, with a reason a person approved: it is where a mutant found not useful is written down.

A changed line no test runs gets no mutant, and is listed. A changed source file no test runs at
all fails the run, when cosmic-ray can make a mutant of the method on its changed lines: they
have code a test should run. Nothing in the source can switch the
gate off: a comment that does is rejected by the scope gate. The run goes at the lowest priority
of the system, so whoever is at the machine comes first.

Exit: 0 every mutant was killed or suppressed; 2 the tests fail before any mutation, or
cosmic-ray is not installed, cannot run or gives no verdict; 3 a mutant lives; 4 the canary
failed. It runs wherever Python runs, Windows included.
"""

import argparse
import ast
import asyncio
import functools
import io
import os
import re
import secrets
import signal
import subprocess
import sys
import tempfile
import time
import tomllib
from collections import defaultdict
from collections.abc import Iterable, Iterator, Mapping, Sequence
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from queue import SimpleQueue
from typing import ClassVar, NamedTuple

from coverage import CoverageData

from forja.checks.changes import added_lines
from forja.core.reports import MutantStatus, ReportFormat
from forja.core.reports.models import ToolMutant
from forja.core.reports.readers import read_mutants
from forja.languages.python import cosmic_ray
from forja.mutation.executor import (
    MIN_TIMEOUT,
    TIMEOUT_FACTOR,
    BaselineFailed,
    TestsDidNotRun,
    TestVerdict,
    baseline,
    copy_of,
)
from forja.mutation.model import Site
from forja.mutation.tool import ALIVE, chosen, makeable, ranges
from forja.toolchain.resolve import with_installed_tools

ROOT = Path(__file__).resolve().parent.parent
SUPPRESSIONS = ROOT / "mutation-suppressions.toml"
COVERAGE = ROOT / "target" / "coverage" / "python"
NL = chr(10)
LCOV = COVERAGE / "lcov.info"  # where the engine looks for the coverage of a Python project
# The integration tests run too: without them the code they alone reach (the call to the agent CLI,
# the way back) counts as untested. Each file only runs the test files that reach it.
TESTS_ENV: dict[str, str] = {}
# Seconds for one test: about ten times the slowest of the project alone (12 s), which went past
# 30 s beside the other runs of a machine of 24 processors. A test that goes past it is a run out
# of time, not a failed test: see PytestRunner.
TEST_TIMEOUT = 120
# the line pytest-timeout writes, in its thread method, before it ends the run of such a test
OUT_OF_TIME = re.compile(rb"^\++ Timeout \++\s*$", re.MULTILINE)
IDLE_PRIORITY_CLASS = 0x00000040  # Windows: runs only when nothing else wants the processor
LOWEST_PRIORITY = 19  # elsewhere: the highest niceness there is


def yield_the_machine() -> None:
    """Give this process the lowest priority of the system. Whatever it starts inherits it: the
    canary, the coverage runs, the unchanged copy and every mutant. A run takes every processor
    for minutes, and whoever is at the machine comes first."""
    if sys.platform == "win32":
        import ctypes  # noqa: PLC0415

        kernel = ctypes.WinDLL("kernel32", use_last_error=True)
        kernel.GetCurrentProcess.restype = ctypes.c_void_p
        kernel.SetPriorityClass.argtypes = [ctypes.c_void_p, ctypes.c_ulong]
        if not kernel.SetPriorityClass(kernel.GetCurrentProcess(), IDLE_PRIORITY_CLASS):
            raise ctypes.WinError(ctypes.get_last_error())
    else:
        os.setpriority(os.PRIO_PROCESS, 0, LOWEST_PRIORITY)


def run(
    *command: str, env: dict[str, str] | None = None, cwd: Path = ROOT
) -> subprocess.CompletedProcess[str]:
    merged = {**os.environ, **(env or {})}
    return subprocess.run(command, cwd=cwd, env=merged, capture_output=True, text=True)


def git(*arguments: str) -> list[str]:
    """What a git command says, a line at a time. The text of a source file is in it, in the
    encoding of the file and not in the one of the console."""
    said = subprocess.run(("git", *arguments), cwd=ROOT, capture_output=True, check=False)
    if said.returncode != 0:
        print(said.stderr.decode("utf-8", errors="replace"), file=sys.stderr)
        raise SystemExit(2)
    return said.stdout.decode("utf-8", errors="replace").splitlines()


def changed_lines(base: str, only: Sequence[str] = ()) -> dict[str, frozenset[int]]:
    """The lines of the Python files under ``src`` that were added or modified since the commit
    ``base``, by file, with every line of the files git does not know yet. With ``only``, the
    ones of those files and no other."""
    patch = git("diff", "--unified=0", "--no-color", "--no-ext-diff", base, "--", "src")
    found: dict[str, set[int]] = defaultdict(set)
    for line in added_lines(tuple(patch)):
        if line.path is not None and line.number is not None:
            found[line.path].add(line.number)
    for fresh in git("ls-files", "--others", "--exclude-standard", "--", "src"):
        if (ROOT / fresh).is_file() and fresh.endswith(".py"):
            text = (ROOT / fresh).read_text(encoding="utf-8")
            found[fresh].update(range(1, len(text.splitlines()) + 1))
    wanted = {Path(name).as_posix() for name in only}
    return {
        path: frozenset(numbers)
        for path, numbers in sorted(found.items())
        if path.endswith(".py") and (ROOT / path).is_file() and (not wanted or path in wanted)
    }


def settings() -> dict[str, list[str]]:
    """``[tool.forja.mutation]`` of pyproject.toml: tests that cannot run where the gate runs."""
    document = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    found: dict[str, list[str]] = document.get("tool", {}).get("forja", {}).get("mutation", {})
    return found


def deselected() -> list[str]:
    return [arg for name in settings().get("deselect", []) for arg in ("--deselect", name)]


LinesToTests = dict[str, dict[int, set[str]]]


def record_coverage(reuse: bool, workers: int) -> tuple[dict[str, list[str]], LinesToTests]:
    """Which test files ran each source file, and which ran each of its lines, from one run of
    the fast tests."""
    COVERAGE.mkdir(parents=True, exist_ok=True)
    data = COVERAGE / ".coverage"
    # the report this script once wrote here: gigabytes nobody reads any more
    (COVERAGE / "contexts.json").unlink(missing_ok=True)
    if not (reuse and data.exists() and LCOV.exists()):
        measure_coverage(data, workers)
    by_line = tests_by_line(recorded_contexts(data))
    tests_of = {
        name: ordered(name, set().union(*lines.values())) for name, lines in by_line.items()
    }
    return {name: tests for name, tests in tests_of.items() if tests}, by_line


def recorded_contexts(data: Path) -> Iterator[tuple[str, dict[int, list[str]]]]:
    """Each measured file of the project with the tests that ran each of its lines, read from
    the coverage data a file at a time. The same thing as a report with every context written
    out weighs gigabytes, on the disk and again in memory."""
    recorded = CoverageData(str(data))
    recorded.read()
    for name in sorted(recorded.measured_files()):
        try:
            inside = Path(name).resolve().relative_to(ROOT).as_posix()
        except ValueError:
            continue
        yield inside, recorded.contexts_by_lineno(name)


def tests_by_line(files: Iterable[tuple[str, Mapping[int, Iterable[str]]]]) -> LinesToTests:
    """The test files that ran each line of each source file, from the contexts of the coverage
    data. A statement of several lines is reached or it is not, so its other lines take the
    tests of the first (as ``widen`` does with the hits)."""
    found: LinesToTests = {}
    for name, by_number in files:
        lines: dict[int, set[str]] = defaultdict(set)
        for written, contexts in by_number.items():
            modules = {module for module in map(test_file, contexts) if module}
            lines[written] |= modules
        path = Path(name) if Path(name).is_absolute() else ROOT / name
        if path.is_file():
            for first, last in statement_spans(path.read_text(encoding="utf-8")):
                for number in range(first + 1, last + 1):
                    lines[number] |= lines.get(first, set())
        found[Path(name).as_posix()] = dict(lines)
    return found


def tests_of_line(by_line: LinesToTests, file: str, line: int, everything: list[str]) -> list[str]:
    """The test files that run ``line``, in the order of ``everything`` (the tests of the whole
    file). A line no test is named for (one that only runs while a module is imported) keeps
    them all."""
    reached = by_line.get(file, {}).get(line)
    return [test for test in everything if test in reached] if reached else everything


def all_test_files() -> list[str]:
    """Every test file, the largest first: a rough order of how long each takes to run."""
    found = [
        path
        for path in (ROOT / "tests").rglob("*.py")
        if path.name.startswith("test_") or path.name.endswith("_test.py")
    ]
    found.sort(key=lambda path: (-path.stat().st_size, path.as_posix()))
    return [path.relative_to(ROOT).as_posix() for path in found]


def shards(files: list[str], count: int) -> list[list[str]]:
    """``files`` dealt into at most ``count`` hands, each of about the same weight, and each
    in the order of the names: the order pytest gives the files of a directory, which some
    tests count on without saying (a fixture one ``conftest.py`` takes from another)."""
    hands = [files[start :: max(1, count)] for start in range(max(1, count))]
    return [sorted(hand) for hand in hands if hand]


SHARD_OK = (0, 5)  # 5: every test of the hand was left out, which is no failure


def measure_coverage(data: Path, workers: int) -> None:
    """Run the fast tests under coverage, the test files dealt into ``workers`` runs that go at
    the same time, and join what each one saw. Every test still runs once, in a process that
    runs its file from start to end, so what each test covers is what one run alone would say."""
    data.unlink(missing_ok=True)
    for stale in COVERAGE.glob(".coverage.part-*"):
        stale.unlink()
    hands = shards(all_test_files(), workers)
    parts = [COVERAGE / f".coverage.part-{number}" for number in range(len(hands))]

    def one(part: Path, files: list[str]) -> subprocess.CompletedProcess[str]:
        return run(
            sys.executable, "-m", "coverage", "run", f"--data-file={part}", "-m", "pytest", "-q",
            "-p", "no:cacheprovider", "--no-header", "-n0", "-m", "not slow", *deselected(),
            *files, env=TESTS_ENV,
        )  # fmt: skip

    with ThreadPoolExecutor(max_workers=len(hands) or 1) as pool:
        finished = list(pool.map(one, parts, hands))
    for tested in finished:
        if tested.returncode not in SHARD_OK:
            print(tested.stdout[-3000:], file=sys.stderr)
            raise SystemExit(2)
    written = [str(part) for part in parts if part.is_file()]
    joined = run(sys.executable, "-m", "coverage", "combine", f"--data-file={data}", *written)
    if joined.returncode != 0:
        print(joined.stderr, file=sys.stderr)
        raise SystemExit(2)
    exported = run(
        sys.executable, "-m", "coverage", "lcov", f"--data-file={data}", "-o", str(LCOV)
    )  # fmt: skip
    if exported.returncode != 0:
        print(exported.stderr, file=sys.stderr)
        raise SystemExit(2)
    LCOV.write_text(widen(LCOV.read_text(encoding="utf-8")), encoding="utf-8")


def statement_spans(source: str) -> list[tuple[int, int]]:
    """First and last line of each statement; of a compound one, only its header."""
    spans = []
    for node in ast.walk(ast.parse(source)):
        if not isinstance(node, ast.stmt):
            continue
        body = getattr(node, "body", None)
        if body and isinstance(body, list) and isinstance(body[0], ast.stmt):
            header_end = max(node.lineno, body[0].lineno - 1)
            spans.append((node.lineno, header_end))
        else:
            spans.append((node.lineno, node.end_lineno or node.lineno))
    return spans


def widen(lcov: str) -> str:
    """Make a statement that spans several lines count as covered on all of them.

    ``coverage`` records the first line of a statement, so a mutation on the second line of a
    call or of a condition would be called uncovered although the statement runs. A statement is
    reached or it is not: the lines after the first take the hits of the first.
    """
    out = []
    for record in lcov.split("end_of_record\n"):
        lines = record.splitlines()
        name = next((line[3:] for line in lines if line.startswith("SF:")), None)
        if name is None:
            continue
        path = Path(name) if Path(name).is_absolute() else ROOT / name
        hits = line_hits(lines)
        if path.is_file():
            spread_hits(hits, statement_spans(path.read_text(encoding="utf-8")))
        out.append(render_record(lines, hits))
    return "".join(out)


def line_hits(lines: list[str]) -> dict[int, int]:
    hits: dict[int, int] = {}
    for line in lines:
        if line.startswith("DA:"):
            number, count = line[3:].split(",")[:2]
            hits[int(number)] = int(count)
    return hits


def spread_hits(hits: dict[int, int], spans: list[tuple[int, int]]) -> None:
    for first, last in spans:
        if hits.get(first, 0) > 0:
            for number in range(first + 1, last + 1):
                hits[number] = max(hits.get(number, 0), hits[first])


def render_record(lines: list[str], hits: dict[int, int]) -> str:
    kept = [line for line in lines if not line.startswith(("DA:", "LF:", "LH:"))]
    end = kept.index("end_of_record") if "end_of_record" in kept else len(kept)
    body = [f"DA:{number},{count}" for number, count in sorted(hits.items())]
    body += [f"LF:{len(hits)}", f"LH:{sum(1 for c in hits.values() if c > 0)}"]
    return NL.join([*kept[:end], *body, "end_of_record"]) + NL


def ordered(source: str, tests: set[str]) -> list[str]:
    """Tests named for the module first: they usually kill a mutant, so ``-x`` stops early."""
    stem = Path(source).stem
    return sorted(tests, key=lambda test: (stem not in Path(test).stem, test))


@functools.cache  # the report names each test once for every line it ran
def test_file(context: str) -> str | None:
    """The test file of a coverage context (``tests.pkg.test_mod.Class.test_x``), if any."""
    parts = [part for part in context.split("|")[0].split(".") if part]
    while parts:
        candidate = Path(*parts).with_suffix(".py")
        if (ROOT / candidate).is_file():
            return candidate.as_posix()
        parts.pop()
    return None


def suppressions() -> list[dict[str, str]]:
    if not SUPPRESSIONS.exists():
        return []
    entries: list[dict[str, str]] = tomllib.loads(SUPPRESSIONS.read_text(encoding="utf-8")).get(
        "suppress", []
    )
    for entry in entries:
        if not all(entry.get(key) for key in ("file", "function", "change", "reason")):
            raise SystemExit(
                f"{SUPPRESSIONS.name}: every entry needs file, function, change, reason"
            )
    return entries


def recorded_hits() -> dict[str, dict[int, int]]:
    """How many times each line of each source file ran, from the coverage report of the last
    run. A line that is not there has no code of its own."""
    found: dict[str, dict[int, int]] = {}
    for record in LCOV.read_text(encoding="utf-8").split("end_of_record" + NL):
        lines = record.splitlines()
        name = next((line[3:] for line in lines if line.startswith("SF:")), None)
        if name is None:
            continue
        path = Path(name) if Path(name).is_absolute() else ROOT / name
        try:
            key = path.resolve().relative_to(ROOT).as_posix()
        except ValueError:
            continue
        found[key] = line_hits(lines)
    return found


def covered_lines() -> dict[str, frozenset[int]]:
    """The lines a test runs, by source file, from the coverage report of the last run."""
    return {
        file: frozenset(number for number, count in hits.items() if count > 0)
        for file, hits in recorded_hits().items()
    }


def missed_lines() -> dict[str, frozenset[int]]:
    """The lines that have code and that no test runs, by source file, from the same report."""
    return {
        file: frozenset(number for number, count in hits.items() if count == 0)
        for file, hits in recorded_hits().items()
    }


def stop_tree(pid: int) -> None:
    """End a process and what it started: a run that hangs must not leave workers behind."""
    if sys.platform == "win32":
        run("taskkill", "/F", "/T", "/PID", str(pid))
    else:
        os.killpg(pid, signal.SIGKILL)


def pytest_command(tests: Sequence[str], deselect: Sequence[str], processes: int = 1) -> list[str]:
    """What runs ``tests``, and stops at the first that fails: in one process, for a mutant, or
    spread over ``processes``, for the unchanged copy.

    ``--timeout``: a mutant that loops forever ends its test in a minute or two, instead of
    waiting ten times the whole unchanged copy for it. The thread method, on every system: it
    writes the same line and ends the run."""
    return [
        sys.executable, "-m", "pytest", "-q", "-x", "-p", "no:cacheprovider",
        f"-n{processes if processes > 1 else 0}",
        f"--timeout={TEST_TIMEOUT}", "--timeout-method=thread",
        "-m", "not slow", *deselect, *tests,
    ]  # fmt: skip


def tests_environment(root: Path) -> dict[str, str]:
    """The environment of the tests of the copy at ``root``: its own source must be the one
    imported, not the installed project's, and no bytecode is written, which could stand for
    the code of a mutant."""
    return {
        **os.environ,
        **TESTS_ENV,
        "PYTHONPATH": str(root / "src"),
        "PYTHONDONTWRITEBYTECODE": "1",
    }


class PytestRunner:
    """Runs ``tests`` in the unchanged copy of the project, spread over ``processes``: every
    one has to pass there, and they are many.

    A test that goes past ``TEST_TIMEOUT`` is a run out of time, the same as a run that goes past
    the limit it was given, and not a failed test.
    """

    __test__: ClassVar[bool] = False

    def __init__(self, tests: list[str], deselect: list[str], processes: int = 1) -> None:
        self.tests, self.deselect = tests, deselect
        self.processes = max(1, processes)

    async def __call__(self, root: Path, timeout: float | None) -> TestVerdict:
        command = pytest_command(self.tests, self.deselect, self.processes)
        env = tests_environment(root)
        with tempfile.TemporaryFile() as said:
            process = await asyncio.create_subprocess_exec(
                *command, cwd=root, env=env, stdout=said, stderr=subprocess.DEVNULL,
                start_new_session=sys.platform != "win32",
            )  # fmt: skip
            try:
                code = await asyncio.wait_for(process.wait(), timeout)
            except TimeoutError:
                stop_tree(process.pid)
                await process.wait()
                return TestVerdict.TIMED_OUT
            said.seek(0)
            a_test_ran_out_of_time = OUT_OF_TIME.search(said.read()) is not None
        if code == 0:
            return TestVerdict.PASSED
        if a_test_ran_out_of_time:
            return TestVerdict.TIMED_OUT
        if code in (1, 2):  # a test failed, or the changed code no longer loads
            return TestVerdict.FAILED
        raise TestsDidNotRun(f"pytest exited with {code}")


def time_limit(tests: list[str], workers: int) -> float:
    """Run ``tests`` once on an unchanged copy of the project, where every one has to pass
    (``BaselineFailed``), and say how long a mutant may run.

    The unchanged copy is run once whatever the number of source files, and a mutant is given
    ten times what it takes. The run is spread over ``workers`` processes and a mutant runs in
    one, so a mutant is given that many times more: never less than ten times the run of one
    process. A mutant that loops does not wait that long: the limit of one test ends it.
    """
    processes = max(1, workers)
    with tempfile.TemporaryDirectory(prefix="forja-mutants-", ignore_cleanup_errors=True) as copies:
        runner = PytestRunner(tests, deselected(), processes)
        seconds = asyncio.run(baseline(ROOT, Path(copies) / "base", runner))
    return max(MIN_TIMEOUT, TIMEOUT_FACTOR * processes * seconds)


# -- cosmic-ray makes and runs the mutants, and the method chooses them ----------------------------


class Broken(Exception):
    """cosmic-ray could not run, ended in error or gave no verdict: nothing is known."""


MODULE = "<module>"  # the name of the function of a mutant that is in none
CANARY_TIMEOUT = 120.0
_SCOPES = (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)


class Pick(NamedTuple):
    """One mutant the method chose, and who judges it."""

    name: str  # what cosmic-ray runs it by
    file: str
    site: Site
    function: str  # the qualified name of the function it is in: the suppressions match on it
    tests: tuple[str, ...]  # the test files that run its line
    every: tuple[str, ...]  # the test files that run its source file


def function_at(source: str, line: int) -> str:
    """The qualified name of the innermost function that holds ``line`` of ``source``: the
    classes and the functions around it, then itself. ``MODULE`` for a line in no function."""
    around = sorted(
        (
            node
            for node in ast.walk(ast.parse(source))
            if isinstance(node, _SCOPES) and node.lineno <= line <= (node.end_lineno or node.lineno)
        ),
        key=lambda node: node.lineno,
    )
    if all(isinstance(node, ast.ClassDef) for node in around):
        return MODULE
    return ".".join(node.name for node in around)


def _cosmic_ray(argv: Sequence[str], copy: Path) -> tuple[ToolMutant, ...]:
    """One step of cosmic-ray in ``copy``, and the mutants of the report it left there."""
    try:
        ran = subprocess.run(
            argv,
            cwd=copy,
            env=tests_environment(copy),
            capture_output=True,
            encoding="utf-8",
            errors="replace",
            check=False,
        )
    except OSError as error:
        raise Broken(f"cosmic-ray cannot run ({error})") from None
    if ran.returncode != 0:
        said = NL.join((ran.stdout + ran.stderr).splitlines()[-15:])
        raise Broken(f"cosmic-ray ended with {ran.returncode}{NL}{said}")
    try:
        text = (copy / cosmic_ray.REPORT).read_text(encoding="utf-8")
        return read_mutants(ReportFormat.COSMIC_RAY_JSON, text, copy)
    except (OSError, ValueError) as error:
        raise Broken(f"the report of cosmic-ray cannot be read ({error})") from None


def list_mutants(
    python: Path, session: Path, copy: Path, files: Sequence[str]
) -> tuple[ToolMutant, ...]:
    """Every mutant cosmic-ray can make of ``files``, in the copy of the project at ``copy``.
    None of them runs. ``session`` is where cosmic-ray keeps the list for the runs to come."""
    return _cosmic_ray(cosmic_ray.list_argv(python, session, tuple(files)), copy)


def run_mutants(
    python: Path,
    session: Path,
    copy: Path,
    names: Sequence[str],
    limit: float,
    tests: Sequence[str],
    deselect: Sequence[str],
) -> dict[str, MutantStatus]:
    """What ``tests`` did about each of the mutants ``names`` of the list in ``session``, run by
    cosmic-ray one after the other in ``copy``, each with ``limit`` seconds. Raises ``Broken``
    when one of them comes back with no verdict."""
    command = tuple(pytest_command(tests, deselect))
    argv = cosmic_ray.run_argv(python, session, tuple(names), limit, command)
    wanted = frozenset(names)
    verdicts: dict[str, MutantStatus] = {
        mutant.id: mutant.status
        for mutant in _cosmic_ray(argv, copy)
        if mutant.id in wanted and mutant.status is not MutantStatus.PENDING
    }
    if len(verdicts) != len(wanted):
        missing = len(wanted) - len(verdicts)
        raise Broken(f"cosmic-ray gave no verdict on {missing} of the {len(wanted)} mutants")
    return verdicts


def choose(
    listed: Sequence[ToolMutant],
    lines: Mapping[str, frozenset[int]],
    covered: Mapping[str, frozenset[int]],
    tests_of: Mapping[str, list[str]],
    by_line: LinesToTests,
    seed: str,
) -> list[Pick]:
    """The mutants of the method, among the ``listed``: on a changed line a test runs, of an
    operator family of the method, in no arid node, one for a line and seven for a file, drawn
    with ``seed``. A source file no test runs gets none."""
    found: list[Pick] = []
    for file, wanted in sorted(lines.items()):
        every = tests_of.get(file)
        if not every:
            continue
        reached = wanted & covered.get(file, frozenset())
        source = (ROOT / file).read_text(encoding="utf-8")
        of_file = [mutant for mutant in listed if mutant.file == file and mutant.line in reached]
        for site, name in chosen(of_file, source, file, seed):
            tests = tests_of_line(by_line, file, site.line, every)
            found.append(
                Pick(name, file, site, function_at(source, site.line), tuple(tests), tuple(every))
            )
    return found


def _together(picks: Iterable[Pick], whole: bool) -> list[tuple[tuple[str, ...], list[str]]]:
    """The mutants that the same test files judge, by those files: the ones of the line of each,
    or with ``whole`` the ones of its source file. The longest lists of tests first."""
    groups: dict[tuple[str, ...], list[str]] = defaultdict(list)
    for pick in picks:
        groups[pick.every if whole else pick.tests].append(pick.name)
    return sorted(groups.items(), key=lambda group: (-len(group[0]), group[0]))


def judge(
    python: Path, session: Path, copies: Sequence[Path], picks: Sequence[Pick], limit: float
) -> tuple[dict[str, MutantStatus], frozenset[str]]:
    """The verdict on each of ``picks``, by the name of the mutant, and the names of the ones
    judged twice.

    Each mutant is first judged by the test files that run its line: a test that never reaches
    the line cannot notice the change. A mutant that lives there is not yet alive: coverage may
    have named the wrong test for a line (what runs while a fixture is set up is counted for the
    test before), so it is judged again by every test file that runs its source file. The
    mutants the same test files judge go to cosmic-ray together, and as many of those runs go
    at once as there are ``copies``, each in a copy of its own."""
    free: SimpleQueue[Path] = SimpleQueue()
    for copy in copies:
        free.put(copy)
    deselect = deselected()

    def one(group: tuple[tuple[str, ...], list[str]]) -> dict[str, MutantStatus]:
        tests, names = group
        copy = free.get()
        try:
            return run_mutants(python, session, copy, names, limit, tests, deselect)
        finally:
            free.put(copy)

    def every(groups: list[tuple[tuple[str, ...], list[str]]]) -> dict[str, MutantStatus]:
        with ThreadPoolExecutor(max_workers=len(copies)) as pool:
            return {
                name: status for found in pool.map(one, groups) for name, status in found.items()
            }

    verdicts = every(_together(picks, whole=False))
    again = [pick for pick in picks if verdicts[pick.name] in ALIVE and pick.tests != pick.every]
    verdicts.update(every(_together(again, whole=True)))
    return verdicts, frozenset(pick.name for pick in again)


def canary(python: Path) -> bool:
    """Prove the harness can tell a mutant from a failed command, before trusting any verdict.

    A tiny project is mutated twice, as the gate does it: tests that check nothing must let the
    mutant live, and tests that check the sum must kill it. A command that fails for its own
    reasons (a wrong path, a missing module) would "kill" both.
    """
    with tempfile.TemporaryDirectory(prefix="forja-canary-", ignore_cleanup_errors=True) as name:
        root, session = Path(name) / "project", Path(name) / cosmic_ray.SESSION
        (root / "src").mkdir(parents=True)
        (root / "tests").mkdir()
        source = "def add(a, b):\n    return a + b\n"
        (root / "src" / "canary.py").write_text(source, "utf-8")
        head = "from canary import add\n\n\ndef test_it():\n    assert "
        (root / "tests" / "test_loose.py").write_text(head + "add(1, 2) is not None\n", "utf-8")
        (root / "tests" / "test_tight.py").write_text(head + "add(1, 2) == 3\n", "utf-8")
        try:
            listed = list_mutants(python, session, root, ["src/canary.py"])
            names = [name for _, name in chosen(listed, source, "src/canary.py", "canary")]
            alive = {
                kind: [
                    status in ALIVE
                    for status in run_mutants(
                        python, session, root, names, CANARY_TIMEOUT, [f"tests/test_{kind}.py"], []
                    ).values()
                ]
                for kind in ("loose", "tight")
            }
        except Broken as error:
            print(error, file=sys.stderr)
            return False
    return bool(names) and all(alive["loose"]) and not any(alive["tight"])


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawTextHelpFormatter
    )
    parser.add_argument("files", nargs="*")
    parser.add_argument("--base", default="HEAD")
    # one per processor: a ceiling, never more runs than there is work for
    parser.add_argument("--max-workers", type=int, default=os.cpu_count() or 1)
    parser.add_argument("--reuse-coverage", action="store_true")
    parser.add_argument("--skip-canary", action="store_true")
    parser.add_argument("--seed", default="")
    return parser.parse_args(argv)


def suppressed(pick: Pick, allowed: list[dict[str, str]]) -> bool:
    return any(
        entry["file"] == pick.file
        and entry["function"] == pick.function
        and entry["change"] == pick.site.description
        for entry in allowed
    )


def _runs(numbers: Iterable[int]) -> str:
    return ", ".join(
        str(first) if first == last else f"{first}-{last}" for first, last in ranges(numbers)
    )


def unseen(
    listed: Sequence[ToolMutant],
    lines: Mapping[str, frozenset[int]],
    tests_of: Mapping[str, list[str]],
) -> dict[str, frozenset[int]]:
    """Of each source file no test runs, the changed lines cosmic-ray can make a mutant of the
    method on, as the gate asks of a file the coverage never saw: they have code a test should
    run. A file with none (only its comments changed) is left out."""
    found: dict[str, frozenset[int]] = {}
    for file, wanted in sorted(lines.items()):
        if tests_of.get(file):
            continue
        source = (ROOT / file).read_text(encoding="utf-8")
        of_file = [mutant for mutant in listed if mutant.file == file and mutant.line in wanted]
        numbers = makeable(of_file, source, file)
        if numbers:
            found[file] = numbers
    return found


def report(
    lines: Mapping[str, frozenset[int]],
    tests_of: Mapping[str, list[str]],
    missed: Mapping[str, frozenset[int]],
    blind: Mapping[str, frozenset[int]],
    picks: Sequence[Pick],
    verdicts: Mapping[str, MutantStatus],
) -> tuple[int, int]:
    """Print what became of the change, a source file at a time; return how many mutants live
    with no suppression that names them and how many changed lines no test runs. A source file
    no test runs counts as one mutant that lives when ``blind`` has lines of it, and stops
    nothing otherwise."""
    allowed = suppressions()
    alive = untested = 0
    for number, (file, wanted) in enumerate(sorted(lines.items()), start=1):
        if not tests_of.get(file):
            if file in blind:
                where = _runs(blind[file])
                print(f"{file}: no test runs it, so no mutant can be judged (line(s) {where})")
                alive += 1
            else:
                print(f"{file}: no test runs it, and its changed lines have nothing to mutate")
            continue
        mine = [pick for pick in picks if pick.file == file]
        place = f"[{number}/{len(lines)}] {file}"
        print(f"{place}: {len(wanted)} changed line(s), {len(mine)} mutant(s)")
        for pick in mine:
            if verdicts[pick.name] in ALIVE and not suppressed(pick, allowed):
                change = pick.site.description
                print(f"SURVIVED {file}:{pick.site.line} {change}  [{pick.function}]")
                alive += 1
        unreached = wanted & missed.get(file, frozenset())
        if unreached:
            untested += len(unreached)
            print(f"{file}: no test runs the changed line(s) {_runs(unreached)} (no mutant)")
    return alive, untested


def mutate(
    python: Path,
    lines: Mapping[str, frozenset[int]],
    tests_of: Mapping[str, list[str]],
    by_line: LinesToTests,
    seed: str,
    workers: int,
) -> int:
    """List, choose, run and report; the exit code of the run."""
    with tempfile.TemporaryDirectory(prefix="forja-mutants-", ignore_cleanup_errors=True) as name:
        base = Path(name)
        first, session = base / "copy-0", base / cosmic_ray.SESSION
        copy_of(ROOT, first)
        listed = list_mutants(python, session, first, sorted(lines))
        blind = unseen(listed, lines, tests_of)
        picks = choose(listed, lines, covered_lines(), tests_of, by_line, seed)
        verdicts: dict[str, MutantStatus] = {}
        if picks:
            of_base = sorted({test for pick in picks for test in pick.every})
            started = time.monotonic()
            print(f"the unchanged copy: {len(of_base)} test file(s), once for every mutant...")
            try:
                limit = time_limit(of_base, workers)
            except (BaselineFailed, TestsDidNotRun) as error:
                print(f"the tests fail before any mutation ({error})")
                return 2
            print(f"the unchanged copy: {time.monotonic() - started:.0f}s")
            runs = len(_together(picks, whole=False))
            copies = [first, *(base / f"copy-{at}" for at in range(1, min(runs, max(1, workers))))]
            for copy in copies[1:]:
                copy_of(ROOT, copy)
            started = time.monotonic()
            print(f"the mutants: {len(picks)}, in {runs} run(s) of cosmic-ray...")
            verdicts, twice = judge(python, session, copies, picks, limit)
            again = f", {len(twice)} judged again by every test" if twice else ""
            print(f"the mutants: {time.monotonic() - started:.0f}s{again}")
        alive, untested = report(lines, tests_of, missed_lines(), blind, picks, verdicts)
    print("mutation: " + ("all mutants killed or suppressed" if not alive else f"{alive} survived"))
    if untested:
        print(f"{untested} changed line(s) no test runs: write a test, or the code is not needed")
    return 3 if alive else 0


def main() -> int:
    args = parse_args()
    yield_the_machine()
    # a line at a time even into a pipe or a file: whoever waits an hour sees where the run is
    if isinstance(sys.stdout, io.TextIOWrapper):
        sys.stdout.reconfigure(line_buffering=True)
    python = cosmic_ray.find_cosmic_ray(with_installed_tools(os.environ))
    if python is None:
        print("cosmic-ray is not installed (forja instalar): nothing makes the mutants")
        return 2
    lines = changed_lines(args.base, args.files)
    if not lines:
        print("no source line changed: nothing to mutate")
        return 0
    seed = args.seed or secrets.token_hex(4)
    print(f"seed: {seed}")
    started = time.monotonic()
    if not args.skip_canary and not canary(python):
        print("the canary failed: the harness cannot tell a mutant from a broken command")
        return 4
    print(f"canary: {time.monotonic() - started:.0f}s")
    started = time.monotonic()
    if not args.reuse_coverage:
        print(f"coverage by test: the fast tests, in {args.max_workers} run(s) at once...")
    tests_of, by_line = record_coverage(args.reuse_coverage, args.max_workers)
    print(f"coverage by test: {time.monotonic() - started:.0f}s")
    try:
        return mutate(python, lines, tests_of, by_line, seed, args.max_workers)
    except Broken as error:
        print(f"no verdict: {error}")
        return 2


if __name__ == "__main__":
    sys.exit(main())
