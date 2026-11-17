"""The mutants of a C# project: the command the adapter plans for Stryker.NET, how the lines of
the attempt are said to it, and where the Stryker.NET the Forja installed is found. No tool runs
here."""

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
)
from forja.core.adapters.scoped import ScopedAdapter
from forja.core.reports import ReportFormat, ReportSpec
from forja.languages.csharp import CSharpAdapter, stryker
from forja.mutation.tool import STRYKER_NET

ASSEMBLY = Path("tools") / "stryker-net" / "5.1.0" / "tools" / "net10.0" / "any" / "Stryker.CLI.dll"
ADAPTER = CSharpAdapter(dotnet=("d",), stryker=ASSEMBLY)
WITHOUT = CSharpAdapter(dotnet=("d",))
CALC = "src/Calc/Calc.cs"
TEXT = "namespace Calc;\n\npublic static class Calculator\n{\n    static int One() => 1;\n}\n"


def write(root: Path, name: str, text: str) -> None:
    (root / name).parent.mkdir(parents=True, exist_ok=True)
    (root / name).write_text(text, encoding="utf-8", newline="")


@pytest.fixture
def project(tmp_path: Path) -> Path:
    (tmp_path / "Calc.sln").write_text("", encoding="utf-8")
    write(tmp_path, CALC, TEXT)
    return tmp_path


def plan(root: Path, *lines: tuple[str, int, int], **options: object) -> CommandPlan | NotSupported:
    request = OperationRequest(root=root, lines=lines or ((CALC, 5, 5),), **options)  # type: ignore[arg-type]
    return ADAPTER.plan(Operation.MUTATION, request)


def planned(root: Path, *lines: tuple[str, int, int], **options: object) -> CommandPlan:
    found = plan(root, *lines, **options)
    assert isinstance(found, CommandPlan), found
    return found


def mutate(found: CommandPlan) -> list[str]:
    """What the command gives ``--mutate``, in its order."""
    argv = found.argv
    return [argv[i + 1] for i, part in enumerate(argv) if part == "--mutate"]


# -- which tool ------------------------------------------------------------------------------------


def test_stryker_net_is_the_tool_of_every_csharp_project(project: Path, tmp_path: Path) -> None:
    alone, empty = tmp_path / "alone", tmp_path / "empty"
    alone.mkdir()
    empty.mkdir()
    (alone / "Calc.Tests.csproj").write_text("", encoding="utf-8")

    assert ADAPTER.mutation_tool(project) == "stryker-net"
    assert ADAPTER.mutation_tool(alone) == "stryker-net"
    # installed or not: without it nothing else runs the mutants of that project
    assert WITHOUT.mutation_tool(project) == "stryker-net"
    assert ADAPTER.mutation_tool(empty) is None


def test_the_adapter_offers_mutation_only_with_stryker_net() -> None:
    assert LanguageCapability.MUTATION in ADAPTER.capabilities
    assert LanguageCapability.MUTATION not in WITHOUT.capabilities
    # the capabilities of the class are not changed by one adapter that has Stryker.NET
    assert LanguageCapability.MUTATION not in CSharpAdapter.capabilities


def test_the_report_is_the_json_of_the_stryker_family_in_the_folder_of_the_mutation() -> None:
    assert ADAPTER.report(Operation.MUTATION) == ReportSpec(
        ReportFormat.MUTATION_ELEMENTS_JSON, ".forja-mutation/reports/mutation.json"
    )
    assert isinstance(WITHOUT.report(Operation.MUTATION), NotSupported)


# -- the command -----------------------------------------------------------------------------------


def test_stryker_net_runs_on_the_solution_with_the_configuration_of_the_forja(
    project: Path,
) -> None:
    found = planned(project, workers=3)

    assert found.argv == (
        "d",
        str(ASSEMBLY),
        "--config-file",
        str(stryker.CONFIG),
        "--solution",
        "Calc.sln",
        "--reporter",
        "json",
        "--output",
        ".forja-mutation",
        "--skip-version-check",
        "--concurrency",
        "3",
        "--mutate",
        "**/src/Calc/Calc.cs{50..76}",
    )
    assert found.cwd == project
    assert ".editorconfig" in found.config_files


def test_without_a_number_of_workers_stryker_net_decides_how_many(project: Path) -> None:
    assert "--concurrency" not in planned(project).argv


def test_a_test_project_alone_is_where_stryker_net_runs_with_no_solution(tmp_path: Path) -> None:
    (tmp_path / "Calc.Tests.csproj").write_text("", encoding="utf-8")
    write(tmp_path, "Calc.cs", TEXT)

    found = planned(tmp_path, ("Calc.cs", 5, 5))

    assert "--solution" not in found.argv
    assert mutate(found) == ["**/Calc.cs{50..76}"]


def test_the_build_of_the_run_goes_to_the_scratch_directory(project: Path, tmp_path: Path) -> None:
    scratch = tmp_path / "scratch"

    found = planned(project, scratch=scratch)

    assert found.env_set["UseArtifactsOutput"] == "true"
    assert found.env_set["ArtifactsPath"] == str(scratch / "build")
    # with none given, where every other build of that directory goes
    assert planned(project).env_set["ArtifactsPath"] == planned(project).env_set["ArtifactsPath"]
    assert "forja" in Path(planned(project).env_set["ArtifactsPath"]).parts


def test_each_file_gets_one_pattern_with_all_its_runs_of_lines(project: Path) -> None:
    write(project, "src/Calc/Other.cs", "class Other\n{\n}\n")
    lines = (
        (CALC, 5, 5),
        ("src/Calc/Other.cs", 1, 2),
        (CALC, 1, 1),
    )

    found = planned(project, *lines)

    assert mutate(found) == [
        "**/src/Calc/Calc.cs{0..15}{50..76}",
        "**/src/Calc/Other.cs{0..13}",
    ]


def test_a_path_with_the_separator_of_windows_is_said_with_the_other(project: Path) -> None:
    assert mutate(planned(project, ("src\\Calc\\Calc.cs", 5, 5))) == ["**/src/Calc/Calc.cs{50..76}"]


def test_a_project_below_the_root_gets_its_lines_by_its_own_paths(tmp_path: Path) -> None:
    (tmp_path / "api").mkdir()
    (tmp_path / "api" / "Calc.sln").write_text("", encoding="utf-8")
    write(tmp_path / "api", CALC, TEXT)
    scoped = ScopedAdapter(ADAPTER, "api")
    lines = ((f"api/{CALC}", 5, 5), ("web/src/calc.ts", 1, 9))

    found = scoped.plan(Operation.MUTATION, OperationRequest(root=tmp_path, lines=lines))

    assert isinstance(found, CommandPlan)
    assert found.cwd == tmp_path / "api"
    assert mutate(found) == ["**/src/Calc/Calc.cs{50..76}"]
    assert scoped.mutation_tool(tmp_path) == "stryker-net"
    assert scoped.report(Operation.MUTATION) == ReportSpec(
        ReportFormat.MUTATION_ELEMENTS_JSON, "api/.forja-mutation/reports/mutation.json"
    )


# -- what cannot be planned ------------------------------------------------------------------------


def test_without_stryker_net_the_mutants_cannot_be_run(project: Path) -> None:
    request = OperationRequest(root=project, lines=((CALC, 5, 5),))

    assert WITHOUT.plan(Operation.MUTATION, request) == NotSupported(
        "mutation", "Stryker.NET is not installed (forja instalar)"
    )


def test_no_lines_and_incremental_mutation_are_not_offered(project: Path) -> None:
    assert ADAPTER.plan(Operation.MUTATION, OperationRequest(root=project)) == NotSupported(
        "mutation", "no lines to mutate"
    )
    assert plan(project, incremental=True) == NotSupported("mutation", "no incremental mutation")


def test_a_directory_with_no_single_solution_or_project_is_not_planned(tmp_path: Path) -> None:
    assert isinstance(plan(tmp_path), NotSupported)


@pytest.mark.parametrize("name", ["src/[id]/A.cs", "a*.cs", "a?.cs", "{a}.cs", "!a.cs", "a]b.cs"])
def test_a_file_stryker_net_would_read_as_a_pattern_is_not_planned(
    project: Path, name: str
) -> None:
    assert plan(project, (name, 1, 2)) == NotSupported(
        "mutation", "a file whose name Stryker.NET would read as a pattern"
    )


@pytest.mark.parametrize("name", ["src/(group)/A.cs", "a+b.cs", "my file.cs", "ação.cs"])
def test_a_name_that_is_no_pattern_is_planned_as_it_is(project: Path, name: str) -> None:
    write(project, name, "class A\n{\n}\n")

    assert mutate(planned(project, (name, 1, 1))) == [f"**/{name}{{0..7}}"]


def test_a_file_that_is_not_there_or_is_not_text_cannot_be_mutated(project: Path) -> None:
    (project / "src" / "Calc" / "Bytes.cs").write_bytes(b"\xff\xfe\x00class")
    refused = NotSupported("mutation", "a file that cannot be read as the compiler reads it")

    assert plan(project, ("src/Calc/Gone.cs", 1, 1)) == refused
    assert plan(project, ("src/Calc/Bytes.cs", 1, 1)) == refused


def test_lines_that_do_not_fit_a_command_line_are_refused(project: Path) -> None:
    lines = []
    for i in range(1500):
        name = f"src/Calc/pkg{i}/AClassWithALongName{i}.cs"
        write(project, name, "class A\n{\n}\n")
        lines.append((name, 1, 1))

    assert plan(project, *lines) == NotSupported(
        "mutation", "the command line would not take these lines"
    )


# -- the lines, as Stryker.NET reads them ----------------------------------------------------------


def test_a_run_of_lines_is_said_from_its_first_character_to_the_end_of_its_last_line() -> None:
    text = "ab\ncd\nef"

    assert stryker.spans(text, [(1, 1)]) == "{0..2}"
    assert stryker.spans(text, [(2, 2)]) == "{3..5}"
    assert stryker.spans(text, [(1, 2), (3, 3)]) == "{0..5}{6..8}"


def test_a_run_that_goes_past_the_text_ends_with_it_and_one_that_starts_after_it_is_left_out() -> (
    None
):
    text = "ab\ncd\nef"

    assert stryker.spans(text, [(3, 9)]) == "{6..8}"
    assert stryker.spans(text, [(4, 5)]) == ""
    assert stryker.spans("ab\ncd\n", [(2, 2)]) == "{3..5}"
    assert stryker.spans("ab\ncd\n", [(2, 3)]) == "{3..6}"


def test_the_places_are_counted_as_the_compiler_counts_them() -> None:
    # a line that ends as in Windows keeps the two characters of its end
    assert stryker.spans("ab\r\ncd\r\n", [(2, 2)]) == "{4..7}"
    # a character outside the first plane is two for UTF-16, and so for the compiler
    assert stryker.spans('"😀"\nb', [(2, 2)]) == "{5..6}"
    assert stryker.spans("ação\nb", [(2, 2)]) == "{5..6}"


def test_the_mark_of_the_encoding_is_not_counted(project: Path) -> None:
    (project / CALC).write_bytes(b"\xef\xbb\xbf" + TEXT.encode("utf-8"))

    assert mutate(planned(project)) == ["**/src/Calc/Calc.cs{50..76}"]


def test_a_file_whose_lines_are_all_after_its_end_gets_no_pattern(project: Path) -> None:
    assert stryker.patterns(project, [(CALC, 40, 41)]) == ()


# -- the configuration -----------------------------------------------------------------------------


def test_the_configuration_of_the_forja_turns_off_what_is_of_no_family_of_the_method() -> None:
    """Every mutator of Stryker.NET 5.1.0 is either turned off here or read by
    ``forja.mutation.tool``: the names are the ones of its ``Mutator`` enumeration."""
    config = json.loads(stryker.CONFIG.read_text(encoding="utf-8"))["stryker-config"]
    every = {
        "Statement", "Arithmetic", "Block", "Equality", "Boolean", "Logical", "Assignment",
        "Unary", "Update", "Checked", "Linq", "String", "Bitwise", "Initializer", "Regex",
        "NullCoalescing", "Math", "StringMethod", "Conditional", "CollectionExpression",
    }  # fmt: skip
    off = set(config["ignore-mutations"])

    assert len(off) == len(config["ignore-mutations"])
    assert off == {
        "String", "StringMethod", "Regex", "Linq", "Math", "Initializer", "CollectionExpression",
        "Checked",
    }  # fmt: skip
    assert off < every
    # the changes of the ones left on that have a name of their own in the report
    assert {name.split()[0] for name in STRYKER_NET} == {
        "Arithmetic", "Bitwise", "Equality", "Conditional", "Logical", "Null", "Boolean",
        "Negate", "Statement", "Block",
    }  # fmt: skip


def test_the_configuration_asks_for_no_score_and_for_the_tests_of_each_mutant() -> None:
    config = json.loads(stryker.CONFIG.read_text(encoding="utf-8"))["stryker-config"]

    assert config["coverage-analysis"] == "perTest"
    assert config["thresholds"]["break"] == 0  # no score decides anything
    assert config["break-on-initial-test-failure"] is True
    assert config["timeout-ratio"] == 10
    assert stryker.REPORT.endswith(f"/{config['report-file-name']}.json")


# -- where it is found -----------------------------------------------------------------------------


def test_stryker_net_is_found_by_its_assembly_on_the_path(tmp_path: Path) -> None:
    home, other = tmp_path / "stryker-net" / "any", tmp_path / "other"
    home.mkdir(parents=True)
    other.mkdir()
    (home / "Stryker.CLI.dll").write_bytes(b"dll")
    (other / "dotnet-stryker.exe").write_bytes(b"exe")  # the command of the user is not it

    path = os.pathsep.join((str(other), "relative", str(tmp_path / "gone"), str(home)))

    assert stryker.find_stryker({"PATH": path}) == home / "Stryker.CLI.dll"
    assert stryker.find_stryker({"PATH": str(other)}) is None
    assert stryker.find_stryker({"PATH": ""}) is None


def test_without_a_path_given_the_one_of_the_process_is_searched(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    (tmp_path / "Stryker.CLI.dll").write_bytes(b"dll")
    monkeypatch.setenv("PATH", str(tmp_path))

    assert stryker.find_stryker() == tmp_path / "Stryker.CLI.dll"
