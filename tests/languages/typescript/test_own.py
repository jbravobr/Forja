"""A JavaScript or TypeScript project that depends on no formatter or no linter gets the Forja's
own: the commands the adapter plans and when an operation cannot be measured, the same with a
``tsconfig.json`` and without one. What the tools print is read by the same readers as the
project's own Prettier and ESLint (``test_adapter``).
"""

import json
import os
from pathlib import Path

import pytest

from forja.core.adapters import CommandPlan, NotSupported, Operation, OperationRequest
from forja.languages.typescript import TypeScriptAdapter
from forja.languages.typescript.adapter import ESLINT_FORMATTER
from forja.languages.typescript.own import SOURCES, find_eslint, find_prettier

KINDS = ["typescript", "javascript"]
PRETTIER = Path("C:/forja/prettier/node_modules/prettier/bin/prettier.cjs")
ESLINT = (
    Path("C:/forja/eslint/node_modules/eslint/bin/eslint.js"),
    Path("C:/forja/eslint/eslint.config.mjs"),
)


def adapter(*, prettier: bool = True, eslint: bool = True) -> TypeScriptAdapter:
    return TypeScriptAdapter(
        node=("n",), prettier=PRETTIER if prettier else None, eslint=ESLINT if eslint else None
    )


def project(root: Path, kind: str, *depends_on: str) -> Path:
    """A project of ``kind`` that depends on its test runner and on what ``depends_on`` names."""
    root.mkdir(parents=True, exist_ok=True)
    packages = {"vitest": "5", **dict.fromkeys(depends_on, "1")}
    (root / "package.json").write_text(json.dumps({"devDependencies": packages}), encoding="utf-8")
    if kind == "typescript":
        (root / "tsconfig.json").write_text("{}", encoding="utf-8")
    return root


def argv(
    node: TypeScriptAdapter, operation: Operation, root: Path, **request: object
) -> tuple[str, ...]:
    answer = node.plan(operation, OperationRequest(root=root, **request))  # type: ignore[arg-type]
    assert isinstance(answer, CommandPlan), answer
    assert answer.cwd == root
    return answer.argv


# -- the commands ---------------------------------------------------------------------------------


@pytest.mark.parametrize("kind", KINDS)
def test_a_project_without_prettier_is_formatted_by_the_forjas(tmp_path: Path, kind: str) -> None:
    root = project(tmp_path, kind)
    files = ("src/a.ts", "src/b.js")

    assert argv(adapter(), Operation.FORMAT, root, files=files, check_only=True) == (
        "n", str(PRETTIER), "-l", "--", *files
    )  # fmt: skip
    assert argv(adapter(), Operation.FORMAT, root, files=files) == (
        "n", str(PRETTIER), "-l", "--write", "--", *files
    )  # fmt: skip


@pytest.mark.parametrize("kind", KINDS)
def test_the_whole_project_is_its_scripts_and_not_every_file_prettier_knows(
    tmp_path: Path, kind: str
) -> None:
    command = argv(adapter(), Operation.FORMAT, project(tmp_path, kind))

    assert command == ("n", str(PRETTIER), "-l", "--write", "--", *SOURCES)
    assert SOURCES[0] == "**/*.{ts,tsx,mts,cts,js,jsx,mjs,cjs}"
    assert set(SOURCES[1:]) == {"!**/dist/**", "!**/build/**", "!**/coverage/**"}


@pytest.mark.parametrize("kind", KINDS)
def test_a_project_without_eslint_is_checked_by_the_forjas_with_its_rules(
    tmp_path: Path, kind: str
) -> None:
    root = project(tmp_path, kind)
    script, rules = ESLINT
    settings = ("--config", str(rules), "-f", ESLINT_FORMATTER)

    assert argv(adapter(), Operation.LINT, root, files=("src/a.ts",)) == (
        "n", str(script), *settings, "--", "src/a.ts"
    )  # fmt: skip
    assert argv(adapter(), Operation.LINT, root) == ("n", str(script), *settings, "--", ".")
    assert argv(adapter(), Operation.LINT_FIX, root, files=("a.js",)) == (
        "n", str(script), *settings, "--fix", "--", "a.js"
    )  # fmt: skip


@pytest.mark.parametrize("kind", KINDS)
def test_what_the_project_depends_on_is_the_one_that_runs(tmp_path: Path, kind: str) -> None:
    root = project(tmp_path, kind, "prettier", "eslint")
    node = adapter()

    assert argv(node, Operation.FORMAT, root)[1] == "node_modules/prettier/bin/prettier.cjs"
    assert argv(node, Operation.FORMAT, root)[-1] == "."  # as the project set its Prettier
    assert argv(node, Operation.LINT, root)[1] == "node_modules/eslint/bin/eslint.js"
    assert "--config" not in argv(node, Operation.LINT, root)
    assert argv(node, Operation.LINT_FIX, root)[1] == "node_modules/eslint/bin/eslint.js"


@pytest.mark.parametrize("kind", KINDS)
def test_each_operation_is_left_to_the_forja_on_its_own(tmp_path: Path, kind: str) -> None:
    node = adapter()
    only_prettier = project(tmp_path / "p", kind, "prettier")
    only_eslint = project(tmp_path / "e", kind, "eslint")

    assert argv(node, Operation.FORMAT, only_prettier)[1].startswith("node_modules")
    assert argv(node, Operation.LINT, only_prettier)[1] == str(ESLINT[0])
    assert argv(node, Operation.FORMAT, only_eslint)[1] == str(PRETTIER)
    assert argv(node, Operation.LINT, only_eslint)[1].startswith("node_modules")


# -- the tool that is missing -------------------------------------------------------------------


@pytest.mark.parametrize("kind", KINDS)
def test_without_the_tool_the_operation_is_not_planned_and_cannot_be_measured(
    tmp_path: Path, kind: str
) -> None:
    root = project(tmp_path, kind)
    node = adapter(prettier=False, eslint=False)

    for operation, tool in (
        (Operation.FORMAT, "prettier"),
        (Operation.LINT, "eslint"),
    ):
        answer = node.plan(operation, OperationRequest(root=root, files=("a.ts",)))
        assert isinstance(answer, NotSupported)
        assert f"{tool} is missing" in answer.reason
        why = node.unmeasurable(operation, root)
        assert why == f"{tool} is not installed (forja instalar installs it)"
    fix = node.plan(Operation.LINT_FIX, OperationRequest(root=root))
    assert isinstance(fix, NotSupported)
    assert "eslint is missing" in fix.reason


@pytest.mark.parametrize("kind", KINDS)
def test_everything_can_be_measured_with_the_tools_or_with_what_the_project_depends_on(
    tmp_path: Path, kind: str
) -> None:
    bare = project(tmp_path / "bare", kind)
    with_its_own = project(tmp_path / "own", kind, "prettier", "eslint")
    operations = (Operation.FORMAT, Operation.LINT)
    without = adapter(prettier=False, eslint=False)

    assert [adapter().unmeasurable(o, bare) for o in operations] == [None, None]
    assert [without.unmeasurable(o, with_its_own) for o in operations] == [None, None]
    assert without.unmeasurable(Operation.BUILD, bare) is None
    assert without.unmeasurable(Operation.LINT_FIX, bare) is None  # asked about the lint itself
    assert without.unmeasurable(Operation.FORMAT, tmp_path / "nowhere") is None


def test_each_missing_tool_is_missed_on_its_own(tmp_path: Path) -> None:
    root = project(tmp_path, "typescript")

    no_prettier = adapter(prettier=False)
    assert no_prettier.unmeasurable(Operation.FORMAT, root) is not None
    assert no_prettier.unmeasurable(Operation.LINT, root) is None
    no_eslint = adapter(eslint=False)
    assert no_eslint.unmeasurable(Operation.FORMAT, root) is None
    assert no_eslint.unmeasurable(Operation.LINT, root) is not None


def test_a_package_that_is_no_project_of_the_adapter_is_not_asked_for_tools(tmp_path: Path) -> None:
    (tmp_path / "package.json").write_text('{"devDependencies": {"husky": "9"}}', encoding="utf-8")

    assert adapter(prettier=False).unmeasurable(Operation.FORMAT, tmp_path) is None


# -- finding the tools ---------------------------------------------------------------------------


def installed(home: Path, package: str, script: str) -> Path:
    """The folder of a package's script, laid out as ``npm ci`` leaves it under ``home``."""
    folder = home / "node_modules" / package / "bin"
    folder.mkdir(parents=True)
    (folder / script).write_text("//", encoding="utf-8")
    return folder


def test_prettier_is_the_script_in_a_directory_of_the_path(tmp_path: Path) -> None:
    folder = installed(tmp_path / "home", "prettier", "prettier.cjs")
    other = tmp_path / "other"
    other.mkdir()

    environ = {"PATH": os.pathsep.join((str(other), str(folder)))}

    assert find_prettier(environ) == folder / "prettier.cjs"
    assert find_prettier({"PATH": str(other)}) is None
    assert find_prettier({}) is None


def test_a_launcher_the_user_installed_is_not_the_forjas_prettier(tmp_path: Path) -> None:
    for name in ("prettier", "prettier.cmd", "prettier.exe"):
        (tmp_path / name).write_text("x", encoding="utf-8")

    assert find_prettier({"PATH": str(tmp_path)}) is None


def test_a_relative_entry_of_the_path_is_never_searched(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    (tmp_path / "prettier.cjs").write_text("//", encoding="utf-8")
    monkeypatch.chdir(tmp_path)

    assert find_prettier({"PATH": "."}) is None
    assert find_prettier({"PATH": ""}) is None


def test_eslint_is_its_script_with_the_rules_at_the_top_of_its_folder(tmp_path: Path) -> None:
    home = tmp_path / "home"
    folder = installed(home, "eslint", "eslint.js")

    assert find_eslint({"PATH": str(folder)}) is None  # a script with no rules beside it

    (home / "eslint.config.mjs").write_text("export default [];", encoding="utf-8")

    assert find_eslint({"PATH": str(folder)}) == (folder / "eslint.js", home / "eslint.config.mjs")
    assert find_eslint({"PATH": str(tmp_path)}) is None
