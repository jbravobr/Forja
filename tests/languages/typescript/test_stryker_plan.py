"""The mutants of a project that runs Jest: the command the adapter plans for StrykerJS, what it
tells it through the environment, and where the StrykerJS the Forja installed is found."""

import json
import os
from pathlib import Path

import pytest

from forja.core.adapters import (
    CommandPlan,
    LanguageCapability,
    NotSupported,
    Operation,
    OperationRequest,
    ToolInfo,
)
from forja.core.adapters.scoped import ScopedAdapter
from forja.core.reports import ReportFormat, ReportSpec
from forja.languages.typescript import TypeScriptAdapter
from forja.languages.typescript.adapter import (
    MUTATION_REPORT,
    STRYKER_CONFIG,
    find_stryker,
)
from tests.core.adapters.conformance import language_problems
from tests.languages.typescript.test_adapter import ADAPTER, make_project

STRYKER = "tools/node_modules/@stryker-mutator/core/bin/stryker.js"
WITH_STRYKER = TypeScriptAdapter(node=("n",), stryker=STRYKER)
LINES = (("src/calc.ts", 5, 7), ("src/calc.ts", 10, 10), ("lib/b.js", 1, 2))


@pytest.fixture
def jest(tmp_path: Path) -> Path:
    return make_project(tmp_path / "jest", jest="30")


def plan_of(root: Path, adapter: TypeScriptAdapter = WITH_STRYKER, **options: object):  # type: ignore[no-untyped-def]
    return adapter.plan(Operation.MUTATION, OperationRequest(root=root, **options))  # type: ignore[arg-type]


def test_stryker_runs_the_mutants_of_a_project_of_jest_and_of_no_other(tmp_path: Path) -> None:
    jest = make_project(tmp_path / "j", jest="30")
    vitest = make_project(tmp_path / "v", vitest="5")
    both = make_project(tmp_path / "b", vitest="5", jest="30")  # the tests run with Vitest
    neither = make_project(tmp_path / "n")

    assert WITH_STRYKER.mutation_tool(jest) == "stryker-js"
    # the tool is the one of the project, installed or not: nothing else runs those mutants
    assert ADAPTER.mutation_tool(jest) == "stryker-js"
    assert [WITH_STRYKER.mutation_tool(root) for root in (vitest, both, neither)] == [None] * 3


def test_the_command_names_the_configuration_of_the_forja_and_says_the_lines(
    jest: Path, tmp_path: Path
) -> None:
    scratch = tmp_path / "scratch"

    plan = plan_of(jest, lines=LINES, scratch=scratch, workers=3)

    assert isinstance(plan, CommandPlan)
    assert plan.argv == ("n", STRYKER, "run", STRYKER_CONFIG)
    assert plan.cwd == jest
    assert json.loads(plan.env_set["FORJA_MUTATE"]) == [
        "src/calc.ts:5-7",
        "src/calc.ts:10-10",
        "lib/b.js:1-2",
    ]
    assert plan.env_set["FORJA_MUTATION_REPORT"] == MUTATION_REPORT
    assert plan.env_set["FORJA_MUTATION_SCRATCH"] == str(scratch)
    assert plan.env_set["FORJA_MUTATION_WORKERS"] == "3"
    assert Path(STRYKER_CONFIG).is_file()


def test_what_is_not_asked_for_is_not_said(jest: Path) -> None:
    plan = plan_of(jest)

    assert isinstance(plan, CommandPlan)
    said = {name for name in plan.env_set if name.startswith("FORJA_")}
    assert said == {"FORJA_MUTATION_REPORT"}


def test_without_stryker_the_mutants_cannot_be_run(jest: Path) -> None:
    assert plan_of(jest, ADAPTER, lines=LINES) == NotSupported(
        "mutation", "StrykerJS is not installed (forja instalar)"
    )


def test_a_project_of_vitest_has_no_tool_for_its_mutants(tmp_path: Path) -> None:
    vitest = make_project(tmp_path / "v", vitest="5")

    assert plan_of(vitest, lines=LINES) == NotSupported(
        "mutation", "no tool runs the mutants of this project"
    )


@pytest.mark.parametrize(
    "name",
    ["app/[id]/page.ts", "a*.ts", "a?.ts", "{a}.ts", "!a.ts", "a]b.ts", "a+(b).ts", "a@(b).ts"],
)
def test_a_file_stryker_would_read_as_a_pattern_is_not_planned(jest: Path, name: str) -> None:
    answer = plan_of(jest, lines=((name, 1, 2),))

    assert answer == NotSupported("mutation", "a file whose name StrykerJS would read as a pattern")


@pytest.mark.parametrize("name", ["app/(group)/a.ts", "a+b.ts", "a@b.ts", "my file.ts", "ação.ts"])
def test_a_name_that_is_no_pattern_is_planned_as_it_is(jest: Path, name: str) -> None:
    plan = plan_of(jest, lines=((name, 1, 2),))

    assert isinstance(plan, CommandPlan)
    assert json.loads(plan.env_set["FORJA_MUTATE"]) == [f"{name}:1-2"]


def test_there_is_no_incremental_mutation(jest: Path) -> None:
    answer = plan_of(jest, incremental=True, changed_files=("src/a.ts",))

    assert answer == NotSupported("mutation", "no incremental mutation")


def test_the_report_and_the_capability_come_with_stryker() -> None:
    assert WITH_STRYKER.report(Operation.MUTATION) == ReportSpec(
        ReportFormat.MUTATION_ELEMENTS_JSON, ".forja-mutation/mutation.json"
    )
    assert LanguageCapability.MUTATION in WITH_STRYKER.capabilities
    assert isinstance(ADAPTER.report(Operation.MUTATION), NotSupported)
    assert LanguageCapability.MUTATION not in ADAPTER.capabilities
    assert LanguageCapability.MUTATION not in TypeScriptAdapter.capabilities


def test_the_tool_of_the_mutants_is_named_with_its_version_probe() -> None:
    info = WITH_STRYKER.tool_info(Operation.MUTATION)

    assert isinstance(info, ToolInfo)
    assert info.tool == "stryker-js"
    assert info.tool_probe.plan.argv == ("n", STRYKER, "--version")
    assert isinstance(ADAPTER.tool_info(Operation.MUTATION), NotSupported)


def test_the_adapter_with_stryker_keeps_every_promise_of_the_interface(
    jest: Path, tmp_path: Path
) -> None:
    problems = language_problems(
        WITH_STRYKER, jest, tmp_path / "scratch", test_id="src/calc.test.ts > calc > adds"
    )

    # a project of Jest has no filter by test and no tests of each line: only Vitest has them,
    # and the adapter declares them for the projects that run it
    assert problems == [
        "declares test_lines but test_lines cannot be planned",
        "declares test_filter_by_test but the filtered plan is NotSupported(what='test', "
        "reason='filtering the tests is offered with vitest only')",
    ]


def test_a_project_below_the_root_gets_its_lines_by_its_own_paths(tmp_path: Path) -> None:
    make_project(tmp_path / "web", jest="30")
    scoped = ScopedAdapter(WITH_STRYKER, "web")
    lines = (("web/src/calc.ts", 5, 7), ("api/main.py", 1, 9))

    plan = scoped.plan(Operation.MUTATION, OperationRequest(root=tmp_path, lines=lines))

    assert isinstance(plan, CommandPlan)
    assert plan.cwd == tmp_path / "web"
    assert json.loads(plan.env_set["FORJA_MUTATE"]) == ["src/calc.ts:5-7"]
    assert scoped.mutation_tool(tmp_path) == "stryker-js"
    assert scoped.report(Operation.MUTATION) == ReportSpec(
        ReportFormat.MUTATION_ELEMENTS_JSON, "web/.forja-mutation/mutation.json"
    )
    # an adapter that names no tool of its own is asked nothing
    assert not hasattr(ScopedAdapter(object(), "web"), "mutation_tool")  # type: ignore[arg-type]


def test_the_stryker_the_forja_installed_is_found_on_the_path(tmp_path: Path) -> None:
    installed = tmp_path / "stryker-js" / "10.1.1" / "node_modules" / "@stryker-mutator" / "core"
    (installed / "bin").mkdir(parents=True)
    (installed / "bin" / "stryker.js").write_text("// stryker", encoding="utf-8")
    other = tmp_path / "somewhere" / "bin"
    other.mkdir(parents=True)
    (other / "stryker.js").write_text("// not the one of the Forja", encoding="utf-8")
    path = os.pathsep.join(
        ["relative/bin", str(other), str(tmp_path / "gone"), str(installed / "bin")]
    )

    assert find_stryker({"PATH": path}) == str(installed / "bin" / "stryker.js")
    assert find_stryker({"PATH": str(other)}) is None
    assert find_stryker({"PATH": ""}) is None


def test_without_a_path_given_the_one_of_the_process_is_searched(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    installed = tmp_path / "node_modules" / "@stryker-mutator" / "core" / "bin"
    installed.mkdir(parents=True)
    (installed / "stryker.js").write_text("// stryker", encoding="utf-8")
    monkeypatch.setenv("PATH", str(installed))

    assert find_stryker() == str(installed / "stryker.js")
