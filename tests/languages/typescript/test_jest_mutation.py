"""Mutation of a TypeScript project that runs Jest, for real: StrykerJS, installed by the installer
of the Forja in a folder of its own, makes and runs the mutants, and the method judges them.

Needs Node and npm, and the network once (the packages of the project and the ones of StrykerJS);
the tests are skipped without them.
"""

import json
import shutil
import subprocess
from pathlib import Path

import pytest

from forja.core.gates.models import Approved, FindingKind, GateResult, Rejected
from forja.languages.typescript import TypeScriptAdapter
from tests.core.idempotency.conftest import Repo
from tests.languages.typescript.test_mutation import NPM, judge_files, link, listing

pytestmark = [
    pytest.mark.slow,
    pytest.mark.skipif(
        shutil.which("node") is None or NPM is None, reason="Node and npm are not installed"
    ),
]

PACKAGES = {
    "typescript": "5.9.3",
    "jest": "30.5.2",
    "@jest/globals": "30.5.2",
    "ts-jest": "29.4.15",
}
FILES = {
    "package.json": json.dumps({"name": "calc", "private": True, "devDependencies": PACKAGES}),
    "tsconfig.json": (
        '{"compilerOptions": {"strict": true, "module": "commonjs", "target": "es2020", '
        '"esModuleInterop": true}}'
    ),
    "jest.config.js": 'module.exports = { preset: "ts-jest", testEnvironment: "node" };\n',
    ".gitignore": "node_modules/\n.forja-coverage/\n",
    "calc.ts": "export function add(a: number, b: number): number {\n  return a + b;\n}\n",
    "calc.test.ts": (
        'import { expect, test } from "@jest/globals";\nimport { add } from "./calc";\n\n'
        'test("add", () => {\n  expect(add(2, 3)).toBe(5);\n});\n'
    ),
}
TEST_ADD = FILES["calc.test.ts"].replace("{ add }", "{ add, sub }")
SUB = "\nexport function sub(a: number, b: number): number {\n  return a - b;\n}\n"
CHECKS = '\ntest("sub", () => {\n  expect(sub(3, 1)).toBe(2);\n});\n'
ONLY_CALLS = '\ntest("sub", () => {\n  sub(3, 1);\n});\n'
# a function that also writes a line of log: the line is arid, and the mutant StrykerJS makes in
# it is no finding
LOGS = (
    "\nexport function sub(a: number, b: number): number {\n"
    '  console.log("sub", a + b);\n  return a - b;\n}\n'
)


@pytest.fixture(scope="session")
def jest_packages(tmp_path_factory: pytest.TempPathFactory) -> Path:
    root = tmp_path_factory.mktemp("jest-packages")
    (root / "package.json").write_text(FILES["package.json"], encoding="utf-8")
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


def judge(
    repo: Repo,
    tmp_path: Path,
    packages: Path,
    stryker: str,
    code: str,
    test_of_sub: str,
    coverage: bool = False,
) -> tuple[GateResult, list[str]]:
    """The verdict on the attempt, and what was in the project before it was judged."""
    changed = {"calc.ts": FILES["calc.ts"] + code, "calc.test.ts": TEST_ADD + test_of_sub}
    before: list[str] = []

    def prepare(root: Path) -> None:
        link(packages, root)
        before.extend(listing(root))

    result = judge_files(
        repo,
        tmp_path,
        FILES,
        changed,
        ("calc.ts",),
        adapter=TypeScriptAdapter(stryker=stryker),
        prepare=prepare,
        coverage=coverage,
    )
    return result, before


def test_a_new_function_the_tests_check_is_approved_and_the_project_is_left_as_it_was(
    repo: Repo, tmp_path: Path, jest_packages: Path, stryker: str
) -> None:
    result, before = judge(repo, tmp_path, jest_packages, stryker, SUB, CHECKS)

    assert isinstance(result, Approved)
    # no file of StrykerJS, no report, no folder of its own: the attempt only changed two files
    assert listing(repo.path) == before


def test_a_test_that_only_calls_leaves_a_mutant_alive(
    repo: Repo, tmp_path: Path, jest_packages: Path, stryker: str
) -> None:
    result, before = judge(repo, tmp_path, jest_packages, stryker, SUB, ONLY_CALLS)

    assert isinstance(result, Rejected)
    assert [(f.target, f.kind, f.message) for f in result.findings] == [
        ("calc.ts:6", FindingKind.LIVE_MUTANT, "change not noticed (survived): a - b -> a + b")
    ]
    assert listing(repo.path) == before


def test_a_new_line_no_test_runs_is_turned_back_by_the_coverage_check(
    repo: Repo, tmp_path: Path, jest_packages: Path, stryker: str
) -> None:
    result, _ = judge(repo, tmp_path, jest_packages, stryker, SUB, "", coverage=True)

    assert isinstance(result, Rejected)
    assert [(f.target, f.kind) for f in result.findings] == [
        ("calc.ts:6", FindingKind.UNTESTED_LINE)
    ]


def test_a_new_file_no_test_imports_is_turned_back_by_the_coverage_check(
    repo: Repo, tmp_path: Path, jest_packages: Path, stryker: str
) -> None:
    """Jest is told to bring every script of the project, so its report has the file no test
    loads, with the code in it as not run. A file of types only, beside it, has no code."""
    changed = {
        "other.ts": SUB.lstrip("\n"),
        "types.d.ts": "export type Pair = [number, number];\n",
    }

    result = judge_files(
        repo,
        tmp_path,
        FILES,
        changed,
        ("other.ts", "types.d.ts"),
        adapter=TypeScriptAdapter(stryker=stryker),
        prepare=lambda root: link(jest_packages, root),
        coverage=True,
    )

    assert isinstance(result, Rejected), result
    # the report of Jest counts the export of the function, in its first line, as code: loading
    # the file would run it
    assert [(f.target, f.kind) for f in result.findings] == [
        ("other.ts:1", FindingKind.UNTESTED_LINE),  # ``export function sub``
        ("other.ts:2", FindingKind.UNTESTED_LINE),  # ``return a - b``
    ]


def test_a_new_file_no_test_imports_has_no_mutant_that_lives(
    repo: Repo, tmp_path: Path, jest_packages: Path, stryker: str
) -> None:
    """Its code is of the coverage check: no test runs it, and the mutation check finds nothing
    in it."""
    changed = {"other.ts": SUB.lstrip("\n")}

    result = judge_files(
        repo,
        tmp_path,
        FILES,
        changed,
        ("other.ts",),
        adapter=TypeScriptAdapter(stryker=stryker),
        prepare=lambda root: link(jest_packages, root),
    )

    assert isinstance(result, Approved), result


def test_a_mutant_in_a_line_of_log_is_no_finding(
    repo: Repo, tmp_path: Path, jest_packages: Path, stryker: str
) -> None:
    result, _ = judge(repo, tmp_path, jest_packages, stryker, LOGS, CHECKS)

    assert isinstance(result, Approved)
