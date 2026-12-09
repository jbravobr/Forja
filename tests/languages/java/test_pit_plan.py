"""The plan of the mutation of a Java project Gradle builds: PIT, started from the build, told the
classes of the files of the attempt. No tool runs here."""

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
from forja.core.reports import ReportFormat, ReportSpec
from forja.languages.java import JavaAdapter, pit
from forja.languages.java.adapter import SOURCE_ROOTS

GRADLE = ("g",)
JARS = Path("tools") / "pit" / "1.30.2"
ADAPTER = JavaAdapter(maven=("m",), gradle=GRADLE, pit=JARS)
CALC = "src/main/java/com/acme/Calc.java"


@pytest.fixture
def project(tmp_path: Path) -> Path:
    (tmp_path / "build.gradle").write_text("plugins { id 'java' }\n", encoding="utf-8")
    write(tmp_path, CALC, "// a sum\npackage com.acme;\n\npublic class Calc {}\n")
    return tmp_path


def write(root: Path, name: str, text: str) -> None:
    (root / name).parent.mkdir(parents=True, exist_ok=True)
    (root / name).write_text(text, encoding="utf-8")


def plan(root: Path, *lines: tuple[str, int, int], **options: object) -> CommandPlan | NotSupported:
    request = OperationRequest(root=root, lines=lines or ((CALC, 4, 4),), **options)  # type: ignore[arg-type]
    return ADAPTER.plan(Operation.MUTATION, request)


def planned(root: Path, *lines: tuple[str, int, int], **options: object) -> CommandPlan:
    found = plan(root, *lines, **options)
    assert isinstance(found, CommandPlan), found
    return found


def said(found: CommandPlan, name: str) -> str:
    """The value of the property ``-D<name>=`` of the command."""
    (value,) = [a.partition("=")[2] for a in found.argv if a.startswith(f"-D{name}=")]
    return value


@pytest.fixture
def maven_project(tmp_path_factory: pytest.TempPathFactory) -> Path:
    root = tmp_path_factory.mktemp("maven")
    (root / "pom.xml").write_text("<project/>", encoding="utf-8")
    write(root, CALC, "package com.acme;\n\npublic class Calc {}\n")
    return root


def test_pit_is_the_tool_of_every_java_project(
    project: Path, maven_project: Path, tmp_path_factory: pytest.TempPathFactory
) -> None:
    assert ADAPTER.mutation_tool(project) == "pit"
    assert ADAPTER.mutation_tool(maven_project) == "pit"
    # installed or not: without it nothing else runs the mutants of that project
    assert JavaAdapter(maven=("m",), gradle=GRADLE).mutation_tool(project) == "pit"
    assert JavaAdapter(maven=("m",)).mutation_tool(maven_project) == "pit"
    assert ADAPTER.mutation_tool(tmp_path_factory.mktemp("empty")) is None


def test_beside_maven_pit_is_started_by_a_launcher_that_runs_maven_first(
    maven_project: Path,
) -> None:
    found = planned(maven_project, workers=2)

    java, launcher, jars, classes, threads, mutators, excluded, *maven = found.argv
    assert Path(java).name.removesuffix(".exe") == "java"
    assert Path(launcher).name == "PitMaven.java"
    assert Path(launcher).is_file()
    assert (jars, classes, threads) == (str(JARS), "com.acme.Calc", "2")
    assert mutators == ",".join(pit.MUTATORS)
    assert excluded == "equals,hashCode,clone,toString"
    # the Maven command the launcher adds its goals to
    assert maven == ["m", "-B", "-ntp"]
    assert found.cwd == maven_project
    assert "pom.xml" in found.config_files


def test_a_maven_project_without_pit_or_with_no_class_plans_no_mutation(
    maven_project: Path,
) -> None:
    request = OperationRequest(root=maven_project, lines=((CALC, 3, 3),))

    assert JavaAdapter(maven=("m",)).plan(Operation.MUTATION, request) == NotSupported(
        "mutation", "PIT is not installed (forja instalar)"
    )
    assert isinstance(plan(maven_project, ("src/main/java/Gone.java", 1, 1)), NotSupported)


def test_the_adapter_offers_mutation_only_with_pit() -> None:
    assert LanguageCapability.MUTATION in ADAPTER.capabilities
    assert LanguageCapability.MUTATION not in JavaAdapter(maven=("m",)).capabilities
    # the capabilities of the class are not changed by one adapter that has PIT
    assert LanguageCapability.MUTATION not in JavaAdapter.capabilities


def test_pit_runs_as_a_task_of_the_build_from_an_init_script(project: Path) -> None:
    found = planned(project, workers=3)

    assert found.argv[:3] == ("g", "--console", "plain")
    assert found.argv[-1] == "forjaMutation"
    script = Path(found.argv[found.argv.index("-I") + 1])
    assert script.name == "mutation.init.gradle"
    assert script.is_file()
    assert said(found, "forja.pit") == str(JARS)
    assert said(found, "forja.pit.classes") == "com.acme.Calc"
    assert said(found, "forja.pit.threads") == "3"
    # which mutators and which methods is said in one place, for Gradle and for Maven
    assert said(found, "forja.pit.mutators") == ",".join(pit.MUTATORS)
    assert said(found, "forja.pit.excluded") == ",".join(pit.EXCLUDED_METHODS)
    assert found.cwd == project


def test_without_a_number_of_workers_pit_gets_one_for_each_processor(
    project: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    assert said(planned(project), "forja.pit.threads") == str(os.cpu_count())
    # and one where the system does not say how many it has
    monkeypatch.setattr(os, "cpu_count", lambda: None)
    assert said(planned(project), "forja.pit.threads") == "1"


def test_each_file_of_the_lines_gives_its_class_once(project: Path) -> None:
    write(
        project, "src/main/java/com/acme/util/Text.java", "package com.acme.util ;\nclass Text {}\n"
    )
    write(project, "src/main/java/Loose.java", "class Loose {}\n")
    lines = (
        (CALC, 4, 4),
        (CALC, 9, 12),
        ("src/main/java/com/acme/util/Text.java", 2, 2),
        ("src/main/java/Loose.java", 1, 1),
    )

    found = planned(project, *lines)

    # the package is the one the file declares, wherever the file is
    assert said(found, "forja.pit.classes") == "Loose,com.acme.Calc,com.acme.util.Text"


@pytest.mark.parametrize(
    "name",
    ["src/main/java/com/acme/Calc&calc.java", "src/main/java/com/acme/a b.java", "x/-D.java"],
)
def test_a_file_whose_name_is_no_class_is_not_put_on_the_command_line(
    project: Path, name: str
) -> None:
    write(project, name, "package com.acme;\n")

    found = plan(project, (name, 1, 1))

    assert isinstance(found, NotSupported)
    assert "class" in found.reason


def test_a_file_that_is_not_there_cannot_be_mutated(project: Path) -> None:
    assert isinstance(plan(project, ("src/main/java/Gone.java", 1, 1)), NotSupported)


def test_without_pit_the_mutation_cannot_run(project: Path) -> None:
    request = OperationRequest(root=project, lines=((CALC, 4, 4),))

    found = JavaAdapter(maven=("m",), gradle=GRADLE).plan(Operation.MUTATION, request)

    assert found == NotSupported("mutation", "PIT is not installed (forja instalar)")


def test_no_lines_and_incremental_mutation_are_not_offered(project: Path) -> None:
    assert isinstance(
        ADAPTER.plan(Operation.MUTATION, OperationRequest(root=project)), NotSupported
    )
    assert isinstance(plan(project, incremental=True), NotSupported)


def test_a_whole_rerun_of_the_tests_is_the_plain_test_command(project: Path) -> None:
    again = ADAPTER.plan(Operation.TEST, OperationRequest(root=project, rerun=True))

    assert again == ADAPTER.plan(Operation.TEST, OperationRequest(root=project))


def test_classes_that_do_not_fit_a_command_line_are_refused(
    project: Path, maven_project: Path
) -> None:
    for root in (project, maven_project):
        lines = []
        for i in range(1500):
            name = f"src/main/java/com/acme/pkg{i}/AClassWithALongName{i}.java"
            write(root, name, f"package com.acme.pkg{i};\n")
            lines.append((name, 1, 1))

        assert isinstance(plan(root, *lines), NotSupported)


def test_the_report_is_pits_xml_in_the_folder_of_the_mutation() -> None:
    assert ADAPTER.report(Operation.MUTATION) == ReportSpec(
        ReportFormat.PIT_XML, ".forja-mutation/mutations.xml", SOURCE_ROOTS
    )
    assert isinstance(JavaAdapter(maven=("m",)).report(Operation.MUTATION), NotSupported)


def test_the_mutators_that_are_on_are_the_ones_a_mutant_is_read_of() -> None:
    """Every mutator PIT turns on by itself, the negation of conditions and the removal of
    non-void calls, and no other: what ``forja.mutation.tool`` reads a mutant of."""
    from forja.mutation.tool import PIT  # noqa: PLC0415

    script = Path(pit.__file__).with_name("init_scripts") / "mutation.init.gradle"
    text = script.read_text(encoding="utf-8")
    names = set(pit.MUTATORS)

    assert len(names) == len(pit.MUTATORS)
    assert names == {
        "MATH",
        "CONDITIONALS_BOUNDARY",
        "NEGATE_CONDITIONALS",
        "REMOVE_CONDITIONALS",
        "INCREMENTS",
        "INVERT_NEGS",
        "TRUE_RETURNS",
        "FALSE_RETURNS",
        "PRIMITIVE_RETURNS",
        "EMPTY_RETURNS",
        "NULL_RETURNS",
        "VOID_METHOD_CALLS",
        "NON_VOID_METHOD_CALLS",
    }
    assert len(PIT) == len(names)
    # a report with no mutant is not an error, with either build tool
    assert "--failWhenNoMutations=false" in text
    assert "--failWhenNoMutations=false" in pit.MAVEN_LAUNCHER.read_text(encoding="utf-8")


def test_pit_is_found_by_the_jar_of_its_command_line_on_the_path(tmp_path: Path) -> None:
    home, other = tmp_path / "pit" / "1.30.2", tmp_path / "other"
    home.mkdir(parents=True)
    other.mkdir()
    (home / "pitest-command-line-1.30.2.jar").write_bytes(b"jar")
    (other / "pitest-1.30.2.jar").write_bytes(b"jar")  # PIT itself is not its command line

    path = os.pathsep.join((str(other), "relative", str(home)))

    assert pit.find_pit({"PATH": path}) == home
    assert pit.find_pit({"PATH": str(other)}) is None
    assert pit.find_pit({"PATH": ""}) is None
