"""The format and the lint of a TypeScript or JavaScript project that depends on neither Prettier
nor ESLint, for real: the two as the Forja installs them, on a TypeScript project, on a JavaScript
one of modules and on a JavaScript one of CommonJS.

Needs Node and both tools on the PATH (``forja instalar`` puts them in the Forja's folder); the
tests are skipped without them. Neither tool reads the project's ``node_modules``, so no package
of the project is installed.
"""

import json
import os
import shutil
import subprocess
from pathlib import Path

import pytest

from forja.core.adapters import CommandPlan, Operation, OperationRequest, Parsed, ToolOutput
from forja.languages.typescript import TypeScriptAdapter
from forja.languages.typescript.own import find_eslint, find_prettier
from tests.cli.test_facade import run_facade

pytestmark = [
    pytest.mark.slow,
    pytest.mark.skipif(
        shutil.which("node") is None or find_prettier() is None or find_eslint() is None,
        reason="Node, Prettier and ESLint are not installed",
    ),
]

TYPESCRIPT = {
    "package.json": json.dumps(
        {"name": "calc", "type": "module", "devDependencies": {"vitest": "5"}}
    ),
    "tsconfig.json": '{"compilerOptions": {"strict": true, "module": "esnext"}}',
    "calc.ts": "export function add(a: number, b: number): number {\n  return a + b;\n}\n",
    "calc.test.ts": (
        'import { expect, test } from "vitest";\nimport { add } from "./calc";\n\n'
        'test("add", () => {\n  expect(add(2, 3)).toBe(5);\n});\n'
    ),
}
MODULES = {
    "package.json": json.dumps(
        {"name": "calc", "type": "module", "devDependencies": {"vitest": "5"}}
    ),
    "calc.js": "export function add(a, b) {\n  return a + b;\n}\n",
    "calc.test.js": (
        'import { expect, test } from "vitest";\nimport { add } from "./calc";\n\n'
        'test("add", () => {\n  expect(add(2, 3)).toBe(5);\n});\n'
    ),
}
COMMONJS = {
    "package.json": json.dumps({"name": "calc", "devDependencies": {"jest": "30"}}),
    "calc.js": "function add(a, b) {\n  return a + b;\n}\n\nmodule.exports = { add };\n",
    "calc.test.js": (
        'const { add } = require("./calc");\n\n'
        'test("add", () => {\n  expect(add(2, 3)).toBe(5);\n});\n'
    ),
}
PROJECTS = {
    "typescript": TYPESCRIPT,
    "javascript-modules": MODULES,
    "javascript-commonjs": COMMONJS,
}
README = "#   Calc\n\n\n* one\n"  # not as Prettier would write it, and not the adapter's to format


@pytest.fixture(params=list(PROJECTS))
def kind(request: pytest.FixtureRequest) -> str:
    return str(request.param)


@pytest.fixture
def project(kind: str, tmp_path: Path) -> Path:
    root = tmp_path / "calc"
    root.mkdir()
    for name, text in {**PROJECTS[kind], "README.md": README}.items():
        (root / name).write_text(text, encoding="utf-8", newline="\n")
    return root


@pytest.fixture
def node() -> TypeScriptAdapter:
    return TypeScriptAdapter(prettier=find_prettier(), eslint=find_eslint())


def source(kind: str, name: str) -> str:
    return f"{name}.ts" if kind == "typescript" else f"{name}.js"


def write(project: Path, name: str, text: str) -> None:
    (project / name).parent.mkdir(parents=True, exist_ok=True)
    (project / name).write_text(text, encoding="utf-8", newline="\n")


def run(plan: CommandPlan) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        plan.argv,
        cwd=plan.cwd,
        env={**os.environ, **plan.env_set},
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        encoding="utf-8",
        check=False,
        timeout=120,
    )


def measured(
    node: TypeScriptAdapter, operation: Operation, root: Path, log: Path, **request: object
) -> list[tuple[str, str, object]]:
    """The operation run as the adapter plans it and read as the adapter reads it."""
    plan = node.plan(operation, OperationRequest(root=root, **request))  # type: ignore[arg-type]
    assert isinstance(plan, CommandPlan), plan
    done = run(plan)
    log.write_text(done.stdout, encoding="utf-8")
    parsed = node.parse(operation, ToolOutput(done.returncode, log, root))
    assert isinstance(parsed, Parsed), (parsed, done.stdout)
    return [(draft.measurement, draft.target.id, draft.value) for draft in parsed.drafts]


def test_the_project_as_it_is_has_nothing_out_of_the_format_and_no_finding(
    node: TypeScriptAdapter, project: Path, kind: str, tmp_path: Path
) -> None:
    files = (source(kind, "calc"), source(kind, "calc.test"))

    assert (
        measured(node, Operation.FORMAT, project, tmp_path / "f", files=files, check_only=True)
        == []
    )
    assert measured(node, Operation.LINT, project, tmp_path / "l", files=files) == []
    assert measured(node, Operation.LINT, project, tmp_path / "l") == []  # the whole project


def test_a_file_out_of_the_format_is_named_and_the_formatter_puts_only_the_scripts_right(
    node: TypeScriptAdapter, project: Path, kind: str, tmp_path: Path
) -> None:
    ugly = source(kind, "src/ugly")
    write(project, ugly, "export   const one=1\n" if "commonjs" not in kind else "const one=1\n")
    write(project, f"dist/{source(kind, 'made')}", "const   made=1\n")
    log = tmp_path / "format.txt"
    files = (source(kind, "calc"), ugly)

    assert measured(node, Operation.FORMAT, project, log, files=files, check_only=True) == [
        ("format.unformatted", ugly, 1)
    ]

    whole = node.plan(Operation.FORMAT, OperationRequest(root=project))
    assert isinstance(whole, CommandPlan)
    assert run(whole).returncode == 0

    assert measured(node, Operation.FORMAT, project, log, files=files, check_only=True) == []
    assert (project / ugly).read_text(encoding="utf-8").endswith("const one = 1;\n")
    assert (project / "README.md").read_text(encoding="utf-8") == README
    assert (project / "package.json").read_text(encoding="utf-8") == PROJECTS[kind]["package.json"]
    made = project / "dist" / source(kind, "made")
    assert made.read_text(encoding="utf-8") == "const   made=1\n"  # what a build wrote


def test_the_settings_the_project_wrote_for_prettier_are_the_ones_the_forjas_reads(
    node: TypeScriptAdapter, project: Path, kind: str, tmp_path: Path
) -> None:
    name = source(kind, "quoted")
    write(project, name, "const one = 'one'\nconsole.log(one)\n")
    log = tmp_path / "format.txt"

    assert measured(node, Operation.FORMAT, project, log, files=(name,), check_only=True) == [
        ("format.unformatted", name, 1)
    ]

    write(project, ".prettierrc", '{"singleQuote": true, "semi": false}\n')

    assert measured(node, Operation.FORMAT, project, log, files=(name,), check_only=True) == []


def test_a_file_that_does_not_parse_is_said_not_to_parse(
    node: TypeScriptAdapter, project: Path, kind: str, tmp_path: Path
) -> None:
    broken = source(kind, "broken")
    write(project, broken, "export function f( {\n")

    found = measured(
        node, Operation.FORMAT, project, tmp_path / "f", files=(broken,), check_only=True
    )

    assert found == [("format.invalid_syntax", broken, 1)]


def test_the_linter_counts_what_the_recommended_rules_find_and_fixes_what_is_safe(
    node: TypeScriptAdapter, project: Path, kind: str, tmp_path: Path
) -> None:
    name = source(kind, "src/loose")
    typed = kind == "typescript"
    exported = "module.exports = { f };\n" if "commonjs" in kind else "export { f };\n"
    write(
        project,
        name,
        "function f(a) {\n  const unused = 1;\n  if (a) {\n  }\n  return !!a ? 1 : 2;\n}\n".replace(
            "f(a)", "f(a: number)" if typed else "f(a)"
        )
        + exported,
    )
    unused = "@typescript-eslint/no-unused-vars" if typed else "no-unused-vars"
    log = tmp_path / "lint.txt"

    found = measured(node, Operation.LINT, project, log, files=(name,))

    assert found == sorted(
        [
            ("lint.no-empty", name, 1),
            ("lint.no-extra-boolean-cast", name, 1),
            (f"lint.{unused}", name, 1),
        ]
    )
    assert found == measured(node, Operation.LINT, project, log)  # the whole project: the same

    fix = node.plan(Operation.LINT_FIX, OperationRequest(root=project, files=(name,)))
    assert isinstance(fix, CommandPlan)
    run(fix)

    assert "return a ? 1 : 2;" in (project / name).read_text(encoding="utf-8")
    assert measured(node, Operation.LINT, project, log, files=(name,)) == sorted(
        [("lint.no-empty", name, 1), (f"lint.{unused}", name, 1)]
    )


def test_a_name_nothing_defines_is_a_finding_in_javascript(
    node: TypeScriptAdapter, project: Path, kind: str, tmp_path: Path
) -> None:
    if kind == "typescript":
        pytest.skip("the compiler says it in TypeScript, and typescript-eslint leaves it to it")
    write(project, "loose.js", "console.log(process.argv, nowhere);\n")

    found = measured(node, Operation.LINT, project, tmp_path / "l", files=("loose.js",))

    assert found == [("lint.no-undef", "loose.js", 1)]  # ``nowhere``; Node's own names are known


def test_the_agent_sees_what_the_linter_finds_in_a_project_without_eslint(
    project: Path, kind: str, capsys: pytest.CaptureFixture[str]
) -> None:
    name = source(kind, "loose")
    write(project, name, "if (true) {\n}\n")

    assert run_facade(["lint"], project, dict(os.environ)) == 1

    shown = capsys.readouterr().out.splitlines()
    assert f"{name}: no-empty (1)" in shown
