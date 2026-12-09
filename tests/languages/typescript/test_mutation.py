"""Mutation of a TypeScript project that runs Vitest, for real: StrykerJS, installed by the
installer of the Forja in a folder of its own, makes and runs the mutants, and the method judges
them.

Needs Node and npm, and the network once (the packages of the project and the ones of StrykerJS);
the tests are skipped without them.
"""

import asyncio
import json
import os
import shutil
import subprocess
from collections.abc import Callable
from pathlib import Path

import pytest

from forja.checks.changes import read_changes
from forja.checks.coverage_gate import CoverageCheck
from forja.checks.mutation import MutationCheck
from forja.checks.tooling import Tools
from forja.core.events import EventLog
from forja.core.gates import GateInput
from forja.core.gates.models import Approved, FindingKind, GateResult, Rejected
from forja.core.states import ExecutionState, Level
from forja.languages.typescript import TypeScriptAdapter
from forja.languages.typescript.adapter import NODE_ENVIRONMENT
from forja.languages.typescript.template import template
from tests.checks.support import RUN, sinks
from tests.core.events.support import FakeClock
from tests.core.idempotency.conftest import Repo

NPM = shutil.which("npm")
pytestmark = [
    pytest.mark.slow,
    pytest.mark.skipif(
        shutil.which("node") is None or NPM is None, reason="Node and npm are not installed"
    ),
]

PACKAGES = {"vitest": "5.0.5", "@vitest/coverage-v8": "5.0.5"}
BASE = {
    "package.json": json.dumps({"name": "calc", "type": "module", "devDependencies": PACKAGES}),
    "tsconfig.json": '{"compilerOptions": {"strict": true, "module": "esnext"}}',
    ".gitignore": "node_modules/\n.forja-coverage/\n",
    "calc.ts": "export function add(a: number, b: number): number {\n  return a + b;\n}\n",
    "calc.test.ts": (
        'import { expect, test } from "vitest";\nimport { add } from "./calc";\n\n'
        'test("add", () => {\n  expect(add(2, 3)).toBe(5);\n});\n'
    ),
}
SUB = "\nexport function sub(a: number, b: number): number {\n  return a - b;\n}\n"
# a function that also writes a line of log: the line is arid, and the mutant StrykerJS makes in
# it is no finding
LOGS = (
    "\nexport function sub(a: number, b: number): number {\n"
    '  console.log("sub", a + b);\n  return a - b;\n}\n'
)
TEST_ADD = BASE["calc.test.ts"].replace("{ add }", "{ add, sub }")
TEST_THAT_CHECKS = TEST_ADD + ('\ntest("sub", () => {\n  expect(sub(3, 1)).toBe(2);\n});\n')
TEST_THAT_ONLY_CALLS = TEST_ADD + '\ntest("sub", () => {\n  sub(3, 1);\n});\n'
TEST_THAT_IS_EMPTY = TEST_ADD + '\ntest("sub", () => {});\n'


@pytest.fixture(scope="session")
def packages(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """The installed packages, once for every test of the run."""
    root = tmp_path_factory.mktemp("node-packages")
    (root / "package.json").write_text(BASE["package.json"], encoding="utf-8")
    assert NPM is not None
    done = subprocess.run(
        [NPM, "install", "--no-audit", "--no-fund", "--loglevel=error"],
        cwd=root,
        capture_output=True,
        text=True,
        check=False,
    )
    if done.returncode != 0:
        pytest.skip(f"the packages could not be installed: {done.stderr[-300:]}")
    return root / "node_modules"


def link(packages: Path, project: Path) -> None:
    target = project / "node_modules"
    try:
        os.symlink(packages, target, target_is_directory=True)
    except OSError:  # Windows without the right to make links
        subprocess.run(["cmd", "/c", "mklink", "/J", str(target), str(packages)], check=True)


def listing(root: Path) -> list[str]:
    """What is in the project, but the history, the packages and the directory the coverage run
    of the gate leaves there, as it did before any tool ran the mutants."""
    left_out = {".git", "node_modules", ".forja-coverage"}
    return sorted(
        path.relative_to(root).as_posix()
        for path in root.rglob("*")
        if not left_out & set(path.relative_to(root).parts)
    )


def judge(
    repo: Repo,
    tmp_path: Path,
    packages: Path,
    stryker: str,
    code: str,
    test_text: str,
    coverage: bool = False,
) -> tuple[GateResult, list[str]]:
    """The verdict on the attempt that adds ``code`` with the given test file, and what was in
    the project before it was judged."""
    changed = {"calc.ts": BASE["calc.ts"] + code, "calc.test.ts": test_text}
    before: list[str] = []

    def prepare(root: Path) -> None:
        link(packages, root)
        before.extend(listing(root))

    result = judge_files(
        repo,
        tmp_path,
        BASE,
        changed,
        ("calc.ts",),
        adapter=TypeScriptAdapter(stryker=stryker),
        prepare=prepare,
        coverage=coverage,
    )
    return result, before


def judge_files(
    repo: Repo,
    tmp_path: Path,
    base: dict[str, str],
    changed: dict[str, str],
    production: tuple[str, ...],
    adapter: TypeScriptAdapter,
    prepare: Callable[[Path], None] | None = None,
    coverage: bool = False,
) -> GateResult:
    """Commit ``base``, prepare the project (``prepare``, once the base is in), write ``changed``
    and judge it as the gate does: by the mutation check or, with ``coverage``, by the coverage
    check."""
    for name, text in base.items():
        (repo.path / name).parent.mkdir(parents=True, exist_ok=True)
        (repo.path / name).write_text(text, encoding="utf-8", newline="\n")
    repo.sh("add", "-A")
    repo.sh("commit", "-m", "project")
    if prepare is not None:
        prepare(repo.path)
    for name, text in changed.items():
        (repo.path / name).parent.mkdir(parents=True, exist_ok=True)
        (repo.path / name).write_text(text, encoding="utf-8", newline="\n")

    log = EventLog.open(tmp_path / "events.jsonl", RUN, clock=FakeClock())
    log.append_transition(Level.EXECUTION, RUN, None, ExecutionState.PREPARING)
    wanted = NODE_ENVIRONMENT | {"TEMP", "TMP", "USERPROFILE", "SYSTEMROOT", "PATHEXT"}
    host_env = {**repo.env, **{k: v for k, v in os.environ.items() if k.upper() in wanted}}
    tools = Tools(
        sinks=sinks,
        log=log,
        level=Level.ATTEMPT,
        target="a",
        logs=tmp_path / "tool-logs",
        host_env=host_env,
    )
    changes = asyncio.run(read_changes(repo.git.at(repo.path)))
    data = GateInput(Path("."), "c" * 40, "t", "s", "a", values={})
    if coverage:
        held = CoverageCheck(tools, adapter, repo.path, changes, production, "typescript")
        return asyncio.run(held.evaluate(data))
    check = MutationCheck(
        tools, adapter, repo.path, changes, production, host_env, language="typescript"
    )
    return asyncio.run(check.evaluate(data))


def test_a_new_function_the_tests_check_is_approved_and_the_project_is_left_as_it_was(
    repo: Repo, tmp_path: Path, packages: Path, stryker: str
) -> None:
    result, before = judge(repo, tmp_path, packages, stryker, SUB, TEST_THAT_CHECKS)

    assert isinstance(result, Approved)
    # no file of StrykerJS, no report, no folder of its own: the attempt only changed two files
    assert listing(repo.path) == before


def test_a_test_that_only_calls_leaves_a_mutant_alive(
    repo: Repo, tmp_path: Path, packages: Path, stryker: str
) -> None:
    result, before = judge(repo, tmp_path, packages, stryker, SUB, TEST_THAT_ONLY_CALLS)

    assert isinstance(result, Rejected)
    assert [(f.target, f.kind, f.message) for f in result.findings] == [
        ("calc.ts:6", FindingKind.LIVE_MUTANT, "change not noticed (survived): a - b -> a + b")
    ]
    assert listing(repo.path) == before


def test_a_new_line_no_test_runs_is_turned_back_by_the_coverage_check(
    repo: Repo, tmp_path: Path, packages: Path, stryker: str
) -> None:
    result, _ = judge(repo, tmp_path, packages, stryker, SUB, TEST_THAT_IS_EMPTY, coverage=True)

    assert isinstance(result, Rejected)
    assert [(f.target, f.kind) for f in result.findings] == [
        ("calc.ts:6", FindingKind.UNTESTED_LINE)
    ]


def test_a_new_file_no_test_imports_is_turned_back_by_the_coverage_check(
    repo: Repo, tmp_path: Path, packages: Path, stryker: str
) -> None:
    """Vitest is told to bring every script of the project, so its report has the file no test
    loads, with the code in it as not run. A file of types only, beside it, has no code."""
    changed = {
        "other.ts": SUB.lstrip("\n"),
        "types.d.ts": "export type Pair = [number, number];\n",
    }

    result = judge_files(
        repo,
        tmp_path,
        BASE,
        changed,
        ("other.ts", "types.d.ts"),
        adapter=TypeScriptAdapter(stryker=stryker),
        prepare=lambda root: link(packages, root),
        coverage=True,
    )

    assert isinstance(result, Rejected), result
    assert [(f.target, f.kind) for f in result.findings] == [
        ("other.ts:2", FindingKind.UNTESTED_LINE)  # ``return a - b``
    ]


def test_a_new_file_no_test_imports_has_no_mutant_that_lives(
    repo: Repo, tmp_path: Path, packages: Path, stryker: str
) -> None:
    """Its code is of the coverage check: no test runs it, and the mutation check finds nothing
    in it."""
    changed = {"other.ts": SUB.lstrip("\n")}

    result = judge_files(
        repo,
        tmp_path,
        BASE,
        changed,
        ("other.ts",),
        adapter=TypeScriptAdapter(stryker=stryker),
        prepare=lambda root: link(packages, root),
    )

    assert isinstance(result, Approved), result


def test_a_mutant_in_a_line_of_log_is_no_finding(
    repo: Repo, tmp_path: Path, packages: Path, stryker: str
) -> None:
    result, _ = judge(repo, tmp_path, packages, stryker, LOGS, TEST_THAT_CHECKS)

    assert isinstance(result, Approved)


def test_a_project_made_by_the_template_measures_its_coverage_and_is_judged(
    repo: Repo, tmp_path: Path, stryker: str
) -> None:
    project = template("calc-tool")
    base = dict(project.files)
    changed = {
        "src/index.ts": base["src/index.ts"]
        + "\nexport function twice(n: number): number {\n  return n * 2;\n}\n",
        "src/index.test.ts": base["src/index.test.ts"].replace(
            'import { version } from "./index";',
            'import { twice, version } from "./index";',
        )
        + '\ntest("twice doubles", () => {\n  expect(twice(4)).toBe(8);\n});\n',
    }

    def install(root: Path) -> None:
        for argv in project.setup:
            program = NPM if argv[0] == "npm" and NPM else argv[0]  # npm is a .cmd on Windows
            subprocess.run([program, *argv[1:]], cwd=root, check=True, capture_output=True)

    result = judge_files(
        repo,
        tmp_path,
        base,
        changed,
        ("src/index.ts",),
        adapter=TypeScriptAdapter(stryker=stryker),
        prepare=install,
    )

    assert isinstance(result, Approved), result
