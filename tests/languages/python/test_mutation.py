"""Mutation of a Python project, for real: cosmic-ray lists the mutants of the files of the
attempt, the method chooses among them, and cosmic-ray runs the chosen ones in a copy.

Needs pytest and coverage.py in the interpreter that runs these tests, and the cosmic-ray the
Forja installs on the PATH; the tests that run it are skipped without it.
"""

import asyncio
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from forja.checks.changes import read_changes
from forja.checks.coverage_gate import CoverageCheck
from forja.checks.mutation import MutationCheck
from forja.checks.tooling import Tools
from forja.core.events import EventLog
from forja.core.gates import GateInput
from forja.core.gates.models import Approved, FindingKind, GateResult, Inconclusive, Rejected
from forja.core.reports import MutantStatus, ReportFormat
from forja.core.reports.readers import read_mutants
from forja.core.states import ExecutionState, Level
from forja.languages.python import PythonAdapter, cosmic_ray
from forja.languages.python.cosmic_ray import find_cosmic_ray
from tests.checks.support import RUN, sinks
from tests.core.events.support import FakeClock
from tests.core.idempotency.conftest import Repo

COSMIC_RAY = find_cosmic_ray()
pytestmark = pytest.mark.slow
needs_cosmic_ray = pytest.mark.skipif(
    COSMIC_RAY is None, reason="the cosmic-ray of the Forja is not installed"
)

PRODUCTION = "src/sample/mod.py"
TEST_FILE = "tests/test_mod.py"
MOD = "def add(a: int, b: int) -> int:\n    return a + b\n"
WITH_SUB = MOD + "\n\ndef sub(a: int, b: int) -> int:\n    return a - b\n"
SUB_LINE = 6
# a line of a log, and beside it a value the tests never look at
WITH_LOG = (
    "import logging\n\nlog = logging.getLogger(__name__)\n\n\n"
    + MOD
    + '\n\ndef sub(a: int, b: int) -> int:\n    log.info("sub %s", a - b)\n    return a - b\n'
)
LOGGED_LINE, RETURNED_LINE = 11, 12
TEST_ADD = "from sample.mod import add\n\n\ndef test_add() -> None:\n    assert add(1, 2) == 3\n"
TEST_THAT_CHECKS = (
    "from sample.mod import add, sub\n\n\n"
    "def test_add() -> None:\n    assert add(1, 2) == 3\n\n\n"
    "def test_sub() -> None:\n    assert sub(3, 1) == 2\n"
)
TEST_THAT_ONLY_CALLS = (
    "from sample.mod import add, sub\n\n\ndef test_add() -> None:\n    add(1, 2)\n    sub(3, 1)\n"
)
BASE = {
    "pyproject.toml": (
        '[project]\nname = "sample"\nversion = "0"\n\n'
        '[tool.pytest.ini_options]\npythonpath = ["src"]\n'
    ),
    "src/sample/__init__.py": "",
    PRODUCTION: MOD,
    TEST_FILE: TEST_ADD,
}
# a module no test imports
UNLOADED = "src/sample/other.py"
UNLOADED_TEXT = '"""Words only."""\n\n\ndef sub(a: int, b: int) -> int:\n    return a - b\n'
# a loop that never ends when the step of its counter is made zero
COUNT = "def count(n: int) -> int:\n    i = 0\n    while i < n:\n        i += 1\n    return i\n"
TEST_COUNT = (
    "from sample.mod import count\n\n\ndef test_count() -> None:\n    assert count(3) == 3\n"
)


def write(root: Path, name: str, text: str) -> None:
    path = root / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")


def judge(
    repo: Repo,
    tmp_path: Path,
    change: dict[str, str] | str,
    adapter: PythonAdapter | None = None,
    coverage: bool = False,
) -> GateResult:
    """Commit the base project, then write ``change`` over it and judge the production files it
    has: by the mutation check or, with ``coverage``, by the coverage check. A text alone is the
    test file that goes with ``sub`` added to the module."""
    if isinstance(change, str):
        change = {PRODUCTION: WITH_SUB, TEST_FILE: change}
    for name, text in BASE.items():
        write(repo.path, name, text)
    repo.sh("add", "-A")
    repo.sh("commit", "-m", "project")
    for name, text in change.items():
        write(repo.path, name, text)

    log = EventLog.open(tmp_path / "events.jsonl", RUN, clock=FakeClock())
    log.append_transition(Level.EXECUTION, RUN, None, ExecutionState.PREPARING)
    host_env = {**os.environ, **repo.env}
    tools = Tools(
        sinks=sinks,
        log=log,
        level=Level.ATTEMPT,
        target="a",
        logs=tmp_path / "tool-logs",
        host_env=host_env,
    )
    changes = asyncio.run(read_changes(repo.git.at(repo.path)))
    production = tuple(name for name in change if name.startswith("src/"))
    data = GateInput(Path("."), "c" * 40, "t", "s", "a", values={})
    adapter = adapter or PythonAdapter(cache_dir=tmp_path / "pycache", cosmic_ray=COSMIC_RAY)
    if coverage:
        held = CoverageCheck(tools, adapter, repo.path, changes, production, "python")
        return asyncio.run(held.evaluate(data))
    check = MutationCheck(
        tools,
        adapter,
        repo.path,
        changes,
        production,
        host_env,
        seed="run",
    )
    return asyncio.run(check.evaluate(data))


def findings(result: GateResult) -> list[tuple[str, str]]:
    assert isinstance(result, Rejected), result
    assert {f.kind for f in result.findings} == {FindingKind.LIVE_MUTANT}
    return sorted((f.target, f.message) for f in result.findings)


@needs_cosmic_ray
def test_a_new_function_the_tests_check_is_approved_and_the_project_is_left_as_it_was(
    repo: Repo, tmp_path: Path
) -> None:
    result = judge(repo, tmp_path, TEST_THAT_CHECKS)

    assert isinstance(result, Approved)
    # cosmic-ray ran in a copy: neither its session nor its report is in the worktree, and the
    # file it writes its mutants over is the one of the copy
    assert not (repo.path / ".forja-mutation").exists()
    assert not list(repo.path.rglob("*.sqlite"))
    assert (repo.path / PRODUCTION).read_text(encoding="utf-8") == WITH_SUB
    changed = repo.sh("status", "--porcelain").split()
    assert sorted(name for name in changed if "/" in name) == [PRODUCTION, TEST_FILE]


@needs_cosmic_ray
def test_a_test_that_only_calls_is_rejected_with_the_change_no_test_noticed(
    repo: Repo, tmp_path: Path
) -> None:
    result = judge(repo, tmp_path, TEST_THAT_ONLY_CALLS)

    ((target, message),) = findings(result)
    assert target == f"{PRODUCTION}:{SUB_LINE}"
    # one of the changes of ``-`` into another arithmetic operator, drawn from the seed
    change = message.removeprefix("change not noticed (survived): - -> ")
    assert change in {"+", "*", "/", "//", "%"}


def test_a_new_line_no_test_runs_is_rejected_by_the_coverage_check(
    repo: Repo, tmp_path: Path
) -> None:
    result = judge(repo, tmp_path, TEST_ADD, coverage=True)

    assert isinstance(result, Rejected)
    assert [(f.target, f.kind) for f in result.findings] == [
        (f"{PRODUCTION}:{SUB_LINE}", FindingKind.UNTESTED_LINE)
    ]
    assert "no test runs this new line" in result.findings[0].message


def test_a_new_module_no_test_imports_is_rejected_by_the_coverage_check(
    repo: Repo, tmp_path: Path
) -> None:
    """coverage.py is told where the modules of the project are imported from, so its report
    brings the file no test loads, with every line of code in it as not run."""
    result = judge(repo, tmp_path, {UNLOADED: UNLOADED_TEXT}, coverage=True)

    assert isinstance(result, Rejected)
    assert [(f.target, f.kind) for f in result.findings] == [
        (f"{UNLOADED}:4", FindingKind.UNTESTED_LINE),  # the ``def``, which only an import runs
        (f"{UNLOADED}:5", FindingKind.UNTESTED_LINE),
    ]


@needs_cosmic_ray
def test_a_new_module_no_test_imports_gets_no_mutant(repo: Repo, tmp_path: Path) -> None:
    """Its lines of code are of the coverage check: none of them has a test, and the mutation
    check makes a mutant on none."""
    result = judge(repo, tmp_path, {UNLOADED: UNLOADED_TEXT})

    assert isinstance(result, Approved)
    assert (repo.path / UNLOADED).read_text(encoding="utf-8") == UNLOADED_TEXT


@needs_cosmic_ray
def test_a_value_no_test_looks_at_is_found_and_a_line_of_a_log_is_not(
    repo: Repo, tmp_path: Path
) -> None:
    result = judge(repo, tmp_path, {PRODUCTION: WITH_LOG, TEST_FILE: TEST_THAT_ONLY_CALLS})

    targets = [target for target, _ in findings(result)]
    assert f"{PRODUCTION}:{RETURNED_LINE}" in targets
    assert f"{PRODUCTION}:{LOGGED_LINE}" not in targets


def test_without_cosmic_ray_the_gate_cannot_say(repo: Repo, tmp_path: Path) -> None:
    adapter = PythonAdapter(cache_dir=tmp_path / "pycache")

    result = judge(repo, tmp_path, TEST_THAT_CHECKS, adapter)

    assert isinstance(result, Inconclusive)
    assert result.detail == (
        "mutation: cosmic-ray cannot run (cosmic-ray is not installed (forja instalar))"
    )


# -- the two steps of cosmic-ray, without the gate -------------------------------------------------


def step(root: Path, argv: tuple[str, ...], env: dict[str, str] | None = None) -> None:
    env = {**os.environ, "PYTHONPATH": str(root / "src")} if env is None else env
    done = subprocess.run(argv, cwd=root, env=env, capture_output=True, text=True, timeout=120)
    assert done.returncode == 0, done.stderr


def report(root: Path) -> dict[tuple[int, str, str], tuple[str, MutantStatus]]:
    """What the report of a step says: the name and the status of each mutant, by its line, its
    operator and what the report says it writes."""
    text = (root / cosmic_ray.REPORT).read_text(encoding="utf-8")
    found = read_mutants(ReportFormat.COSMIC_RAY_JSON, text, root)
    assert {m.file for m in found} == {PRODUCTION}
    return {(m.line, m.operator, m.replacement): (m.id, m.status) for m in found}


@needs_cosmic_ray
def test_cosmic_ray_lists_its_mutants_where_nothing_says_what_the_home_of_the_user_is(
    tmp_path: Path,
) -> None:
    """The parser it reads the code with asks for the home when it is loaded, and breaks without
    an answer: the Forja hands its children only the variables they are known to need."""
    assert COSMIC_RAY is not None
    root, session = tmp_path / "project", tmp_path / "scratch" / cosmic_ray.SESSION
    write(root, PRODUCTION, MOD)
    kept = {name: os.environ[name] for name in ("SYSTEMROOT", "PATH") if name in os.environ}

    step(root, cosmic_ray.list_argv(COSMIC_RAY, session, (PRODUCTION,)), env=kept)

    assert {status for _, status in report(root).values()} == {MutantStatus.PENDING}


@needs_cosmic_ray
def test_cosmic_ray_lists_every_mutant_and_runs_only_the_ones_it_is_told_to(tmp_path: Path) -> None:
    assert COSMIC_RAY is not None
    root, session = tmp_path / "project", tmp_path / "scratch" / cosmic_ray.SESSION
    for name, text in {**BASE, PRODUCTION: COUNT, TEST_FILE: TEST_COUNT}.items():
        write(root, name, text)
    tests = (sys.executable, "-m", "pytest", "-p", "no:cacheprovider", "-q", "-x")

    step(root, cosmic_ray.list_argv(COSMIC_RAY, session, (PRODUCTION,)))

    listed = report(root)
    assert {status for _, status in listed.values()} == {MutantStatus.PENDING}
    less_than = listed[(3, "core/ReplaceComparisonOperator_Lt_GtE", "")][0]
    start_at_one = listed[(2, "core/NumberReplacer", "+1")][0]
    step_of_zero = listed[(4, "core/NumberReplacer", "-1")][0]

    names = (less_than, start_at_one, step_of_zero)
    step(root, cosmic_ray.run_argv(COSMIC_RAY, session, names, 3.0, tests))

    ran = {name: status for name, status in report(root).values()}
    # the others were skipped, and say nothing
    assert ran == {
        less_than: MutantStatus.KILLED,
        start_at_one: MutantStatus.SURVIVED,  # the loop ends in the same place
        step_of_zero: MutantStatus.TIMEOUT,  # the loop never ends: stopped after three seconds
    }
    # the file is as it was, and what cosmic-ray wrote is in the folder of the mutation
    assert (root / PRODUCTION).read_text(encoding="utf-8") == COUNT
    left = {p.relative_to(root).parts[0] for p in root.rglob("*") if p.is_file()}
    assert left == {"pyproject.toml", "src", "tests", ".forja-mutation"}
    assert json.loads((root / cosmic_ray.REPORT).read_text(encoding="utf-8").splitlines()[0])
