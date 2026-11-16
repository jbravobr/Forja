"""A Java project that declares no formatter or no linter gets the Forja's own: the commands the
adapter plans and what it reads back, the same under Maven and under Gradle.

The outputs below are what google-java-format 2.0.0 and PMD 7.29.0 printed on Windows, on a
project with a file in the canonical format (``Bom``), one out of it with two PMD findings
(``Ruim``) and one that is not Java (``Quebrado``).
"""

import os
from pathlib import Path

import pytest

from forja.core.adapters import (
    CommandPlan,
    NotSupported,
    Operation,
    OperationRequest,
    Parsed,
    ToolOutput,
    Unparseable,
)
from forja.languages.java import JavaAdapter, own
from forja.languages.java.own import find_google_java_format, find_pmd

FORMATTER = ("gjf",)
POM = "<project>{plugins}</project>"
SPOTLESS = "<artifactId>spotless-maven-plugin</artifactId>"
PMD_PLUGIN = "<artifactId>maven-pmd-plugin</artifactId>"
BUILDS = ["maven", "gradle"]

UNFORMATTED = "src\\main\\java\\demo\\Ruim.java\n"
BROKEN = (
    "src\\main\\java\\demo\\Quebrado.java:3:10: error: illegal start of type\n"
    "  int f( {\n"
    "         ^\n"
    "src\\main\\java\\demo\\Quebrado.java:4:2: error: reached end of file while parsing\n"
    "}\n"
    " ^\n"
    "src\\main\\java\\demo\\Ruim.java\n"
)
FINDINGS = (
    ".\\src\\main\\java\\demo\\Ruim.java:6:\tUnusedPrivateField:\t"
    "Avoid unused private fields such as 'sobra'.\n"
    ".\\src\\main\\java\\demo\\Ruim.java:7:\tEmptyControlStatement:\tEmpty if statement\n"
    ".\\target\\generated\\Ruim.java:6:\tUnusedPrivateField:\t"
    "Avoid unused private fields such as 'sobra'.\n"
    ".\\build\\generated\\Ruim.java:7:\tEmptyControlStatement:\tEmpty if statement\n"
    ".\\src\\main\\java\\demo\\Quebrado.java\t-\tParseException: Parse exception in file "
    "'.\\src\\main\\java\\demo\\Quebrado.java' at line 3, column 10: Encountered \"{\".\n"
    "Was expecting:\n"
    '    ")" ...\n'
    "[INFO] An error occurred while executing PMD.\n"
    "[INFO] Found 4 violations. There was 1 processing error.\n"
)
CLEAN = "[INFO] Found no violations.\n"


def adapter(tmp_path: Path, *, formatter: bool = True, pmd: bool = True) -> JavaAdapter:
    return JavaAdapter(
        maven=("m",),
        gradle=("g",),
        cache_dir=tmp_path / "cache",
        google_java_format=FORMATTER if formatter else None,
        pmd=tmp_path / "pmd-home" if pmd else None,
    )


def project(root: Path, build: str, declared: str = "") -> Path:
    """A project of ``build`` that declares what ``declared`` names: ``format``, ``lint``."""
    root.mkdir(parents=True, exist_ok=True)
    if build == "maven":
        plugins = (SPOTLESS if "format" in declared else "") + (
            PMD_PLUGIN if "lint" in declared else ""
        )
        (root / "pom.xml").write_text(POM.format(plugins=plugins), encoding="utf-8")
    else:
        spotless = "id 'com.diffplug.spotless' version '7.0.2'" if "format" in declared else ""
        pmd = "id 'pmd'" if "lint" in declared else ""
        text = f"plugins {{\n id 'java'\n {spotless}\n {pmd}\n}}\n"
        (root / "build.gradle").write_text(text, encoding="utf-8")
    return root


def java_file(root: Path, path: str) -> None:
    (root / path).parent.mkdir(parents=True, exist_ok=True)
    (root / path).write_text("class A {}\n", encoding="utf-8")


def argv(java: JavaAdapter, operation: Operation, root: Path, **request: object) -> tuple[str, ...]:
    answer = java.plan(operation, OperationRequest(root=root, **request))  # type: ignore[arg-type]
    assert isinstance(answer, CommandPlan), answer
    assert answer.cwd == root
    return answer.argv


def read(
    java: JavaAdapter, operation: Operation, root: Path, text: str, code: int | None
) -> object:
    log = root / "tool.log"
    log.write_text(text, encoding="utf-8")
    return java.parse(operation, ToolOutput(code, log, root))


def facts(result: object) -> list[tuple[str, str, object]]:
    assert isinstance(result, Parsed), result
    return [(d.measurement, d.target.id, d.value) for d in result.drafts]


# -- the commands ---------------------------------------------------------------------------------


@pytest.mark.parametrize("build", BUILDS)
def test_a_project_without_a_formatter_is_formatted_by_google_java_format(
    tmp_path: Path, build: str
) -> None:
    root = project(tmp_path / "p", build)
    java = adapter(tmp_path)
    files = ("src/main/java/A.java", "src/test/java/ATest.java")

    named = tuple(f"./{name}" for name in files)
    assert argv(java, Operation.FORMAT, root, files=files, check_only=True) == (
        "gjf", "--dry-run", *named
    )  # fmt: skip
    assert argv(java, Operation.FORMAT, root, files=files) == ("gjf", "--replace", *named)


def test_a_file_named_like_an_option_is_given_as_a_path(tmp_path: Path) -> None:
    root = project(tmp_path / "p", "maven")
    files = ("--replace.java", "@options.java")

    command = argv(adapter(tmp_path), Operation.FORMAT, root, files=files, check_only=True)

    assert command == ("gjf", "--dry-run", "./--replace.java", "./@options.java")


@pytest.mark.parametrize("build", BUILDS)
def test_the_whole_project_is_every_java_file_outside_what_a_build_writes(
    tmp_path: Path, build: str
) -> None:
    root = project(tmp_path / "p", build)
    for path in (
        "src/main/java/demo/B.java",
        "src/main/java/demo/A.java",
        "src/main/java/demo/notes.txt",
        "target/generated/G.java",
        "build/generated/G.java",
        ".gradle/x/G.java",
    ):
        java_file(root, path)

    command = argv(adapter(tmp_path), Operation.FORMAT, root)

    assert command == (
        "gjf", "--replace", "./src/main/java/demo/A.java", "./src/main/java/demo/B.java"
    )  # fmt: skip


@pytest.mark.parametrize("build", BUILDS)
def test_a_project_with_no_java_file_has_nothing_to_format(tmp_path: Path, build: str) -> None:
    root = project(tmp_path / "p", build)

    answer = adapter(tmp_path).plan(Operation.FORMAT, OperationRequest(root=root))

    assert isinstance(answer, NotSupported)
    assert "no Java file" in answer.reason


def test_more_files_than_a_command_line_takes_go_in_a_file_of_their_names(tmp_path: Path) -> None:
    root = project(tmp_path / "p", "maven")
    files = tuple(f"src/main/java/demo/deep/package/Class{n:05}.java" for n in range(2000))

    command = argv(adapter(tmp_path), Operation.FORMAT, root, files=files, check_only=True)

    assert command[:2] == ("gjf", "--dry-run")
    assert len(command) == 3 and command[2].startswith("@")
    listed = Path(command[2][1:])
    assert listed.parent == tmp_path / "cache" / "lists"
    assert listed.read_text(encoding="utf-8").splitlines() == [f"./{name}" for name in files]
    again = argv(adapter(tmp_path), Operation.FORMAT, root, files=files, check_only=True)
    assert again == command  # the same files, the same file


def test_a_list_too_long_with_a_space_in_a_path_is_not_planned(tmp_path: Path) -> None:
    root = project(tmp_path / "p", "maven")
    files = tuple(f"src/main/java/my demo/deep/package/Class{n:05}.java" for n in range(2000))

    answer = adapter(tmp_path).plan(Operation.FORMAT, OperationRequest(root=root, files=files))

    assert isinstance(answer, NotSupported)
    assert "command line" in answer.reason


@pytest.mark.parametrize("build", BUILDS)
def test_a_project_without_a_linter_is_checked_by_pmd_started_from_java(
    tmp_path: Path, build: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("JAVA_HOME", str(tmp_path / "no-jdk"))
    monkeypatch.setenv("PATH", "")
    root = project(tmp_path / "p", build)
    home = tmp_path / "pmd-home"

    whole = argv(adapter(tmp_path), Operation.LINT, root)

    classpath = os.pathsep.join((str(home / "conf"), str(home / "lib" / "*")))
    assert whole[:5] == ("java", "-cp", classpath, "net.sourceforge.pmd.cli.PmdCli", "check")
    assert whole[5:7] == ("-d", ".")
    assert whole[7:] == (
        "-R", "rulesets/java/quickstart.xml", "-f", "text",
        "--no-cache", "--no-progress", "--no-fail-on-violation", "--no-fail-on-error",
    )  # fmt: skip


def test_the_files_pmd_checks_are_named_in_a_file_one_in_each_line(tmp_path: Path) -> None:
    root = project(tmp_path / "p", "gradle")
    files = ("src/main/java/my demo/A.java", "src/main/java/B.java")

    command = argv(adapter(tmp_path), Operation.LINT, root, files=files)

    assert command[5] == "--file-list"
    assert Path(command[6]).read_text(encoding="utf-8") == "\n".join(files) + "\n"
    assert "-d" not in command


def test_a_second_list_of_files_goes_beside_the_first(tmp_path: Path) -> None:
    root = project(tmp_path / "p", "gradle")
    java = adapter(tmp_path)

    first = argv(java, Operation.LINT, root, files=("src/main/java/A.java",))
    second = argv(java, Operation.LINT, root, files=("src/main/java/B.java",))

    assert first[6] != second[6]
    assert Path(first[6]).read_text(encoding="utf-8") == "src/main/java/A.java\n"
    assert Path(second[6]).read_text(encoding="utf-8") == "src/main/java/B.java\n"


@pytest.mark.parametrize("build", BUILDS)
def test_what_the_project_declares_still_runs_through_its_build_tool(
    tmp_path: Path, build: str
) -> None:
    root = project(tmp_path / "p", build, declared="format lint")
    java = adapter(tmp_path)
    tool = "m" if build == "maven" else "g"

    assert argv(java, Operation.FORMAT, root, check_only=True)[0] == tool
    assert argv(java, Operation.LINT, root)[0] == tool


@pytest.mark.parametrize("build", BUILDS)
def test_each_operation_is_left_to_the_forja_on_its_own(tmp_path: Path, build: str) -> None:
    java = adapter(tmp_path)
    tool = "m" if build == "maven" else "g"
    only_format = project(tmp_path / "f", build, declared="format")
    only_lint = project(tmp_path / "l", build, declared="lint")
    java_file(only_lint, "src/main/java/A.java")

    assert argv(java, Operation.FORMAT, only_format, check_only=True)[0] == tool
    assert argv(java, Operation.LINT, only_format)[3] == "net.sourceforge.pmd.cli.PmdCli"
    assert argv(java, Operation.FORMAT, only_lint, check_only=True)[0] == "gjf"
    assert argv(java, Operation.LINT, only_lint)[0] == tool


@pytest.mark.parametrize("build", BUILDS)
def test_no_safe_fix_of_the_lint_is_offered(tmp_path: Path, build: str) -> None:
    root = project(tmp_path / "p", build)

    assert isinstance(
        adapter(tmp_path).plan(Operation.LINT_FIX, OperationRequest(root=root)), NotSupported
    )


# -- the tool that is missing -------------------------------------------------------------------


@pytest.mark.parametrize("build", BUILDS)
def test_without_the_tool_the_operation_is_not_planned_and_cannot_be_measured(
    tmp_path: Path, build: str
) -> None:
    root = project(tmp_path / "p", build)
    java = adapter(tmp_path, formatter=False, pmd=False)

    for operation, tool in ((Operation.FORMAT, "google-java-format"), (Operation.LINT, "pmd")):
        answer = java.plan(operation, OperationRequest(root=root, files=("A.java",)))
        assert isinstance(answer, NotSupported)
        assert f"{tool} is missing" in answer.reason
        why = java.unmeasurable(operation, root)
        assert why == f"{tool} is not installed (forja instalar installs it)"


@pytest.mark.parametrize("build", BUILDS)
def test_everything_can_be_measured_with_the_tools_or_with_what_the_project_declares(
    tmp_path: Path, build: str
) -> None:
    bare = project(tmp_path / "bare", build)
    declared = project(tmp_path / "declared", build, declared="format lint")
    operations = (Operation.FORMAT, Operation.LINT)

    assert [adapter(tmp_path).unmeasurable(o, bare) for o in operations] == [None, None]
    without = adapter(tmp_path, formatter=False, pmd=False)
    assert [without.unmeasurable(o, declared) for o in operations] == [None, None]
    assert without.unmeasurable(Operation.BUILD, bare) is None
    assert without.unmeasurable(Operation.LINT_FIX, bare) is None
    assert without.unmeasurable(Operation.FORMAT, tmp_path / "nowhere") is None


def test_each_missing_tool_is_missed_on_its_own(tmp_path: Path) -> None:
    root = project(tmp_path / "p", "maven")

    no_formatter = adapter(tmp_path, formatter=False)
    assert no_formatter.unmeasurable(Operation.FORMAT, root) is not None
    assert no_formatter.unmeasurable(Operation.LINT, root) is None
    no_pmd = adapter(tmp_path, pmd=False)
    assert no_pmd.unmeasurable(Operation.FORMAT, root) is None
    assert no_pmd.unmeasurable(Operation.LINT, root) is not None


# -- reading what they print ---------------------------------------------------------------------


@pytest.mark.parametrize("build", BUILDS)
def test_the_files_google_java_format_would_change_are_not_in_the_format(
    tmp_path: Path, build: str
) -> None:
    root = project(tmp_path / "p", build)
    java = adapter(tmp_path)

    result = read(java, Operation.FORMAT, root, UNFORMATTED, 0)

    assert facts(result) == [("format.unformatted", "src/main/java/demo/Ruim.java", 1)]
    assert facts(read(java, Operation.FORMAT, root, "", 0)) == []


def test_a_file_that_is_not_java_is_told_apart_from_one_out_of_the_format(tmp_path: Path) -> None:
    root = project(tmp_path / "p", "maven")

    result = read(adapter(tmp_path), Operation.FORMAT, root, BROKEN, 1)

    assert facts(result) == [
        ("format.invalid_syntax", "src/main/java/demo/Quebrado.java", 1),
        ("format.unformatted", "src/main/java/demo/Ruim.java", 1),
    ]


def test_a_formatter_that_fails_without_saying_which_file_is_not_understood(
    tmp_path: Path,
) -> None:
    root = project(tmp_path / "p", "maven")
    java = adapter(tmp_path)

    assert isinstance(read(java, Operation.FORMAT, root, UNFORMATTED, 1), Unparseable)
    assert isinstance(read(java, Operation.FORMAT, root, UNFORMATTED, 2), Unparseable)
    assert isinstance(read(java, Operation.FORMAT, root, UNFORMATTED, None), Unparseable)


@pytest.mark.parametrize("build", BUILDS)
def test_the_findings_of_pmd_are_counted_by_file_and_rule_and_a_file_it_cannot_read_is_one(
    tmp_path: Path, build: str
) -> None:
    root = project(tmp_path / "p", build)
    java = adapter(tmp_path)

    result = read(java, Operation.LINT, root, FINDINGS + FINDINGS.splitlines()[0] + "\n", 0)

    assert facts(result) == [
        ("lint.pmd.ParseException", "src/main/java/demo/Quebrado.java", 1),
        ("lint.pmd.EmptyControlStatement", "src/main/java/demo/Ruim.java", 1),
        ("lint.pmd.UnusedPrivateField", "src/main/java/demo/Ruim.java", 2),
    ]
    assert facts(read(java, Operation.LINT, root, CLEAN, 0)) == []


def test_pmd_ending_in_any_other_way_is_not_understood(tmp_path: Path) -> None:
    root = project(tmp_path / "p", "maven")
    java = adapter(tmp_path)

    for code in (1, 4, 5, None):
        assert isinstance(read(java, Operation.LINT, root, FINDINGS, code), Unparseable)


@pytest.mark.parametrize("build", BUILDS)
def test_the_output_of_a_declared_tool_is_not_read_as_the_forjas_own(
    tmp_path: Path, build: str
) -> None:
    root = project(tmp_path / "p", build, declared="format lint")
    java = adapter(tmp_path)
    java.detect(root)

    assert facts(read(java, Operation.FORMAT, root, UNFORMATTED, 0)) == []
    assert facts(read(java, Operation.LINT, root, FINDINGS, 0)) == []


# -- finding the tools ---------------------------------------------------------------------------


def executable(folder: Path, name: str) -> Path:
    folder.mkdir(parents=True, exist_ok=True)
    for suffix in ("", ".exe", ".bat"):
        (folder / f"{name}{suffix}").write_text("x", encoding="utf-8")
        (folder / f"{name}{suffix}").chmod(0o755)
    return folder


def test_the_formatter_is_the_one_on_the_path(tmp_path: Path) -> None:
    folder = executable(tmp_path / "tools", "google-java-format")

    found = find_google_java_format({"PATH": str(folder)})

    assert found is not None
    assert Path(found[0]).parent == folder
    assert find_google_java_format({"PATH": str(tmp_path / "empty")}) is None


def test_pmd_is_the_folder_above_the_launcher_on_the_path(tmp_path: Path) -> None:
    home = tmp_path / "pmd-bin-7.29.0"
    executable(home / "bin", "pmd")
    (home / "lib").mkdir()

    assert find_pmd({"PATH": str(home / "bin")}) == home.resolve()
    assert find_pmd({"PATH": str(tmp_path / "empty")}) is None


def test_a_launcher_called_pmd_with_no_classes_beside_it_is_not_pmd(tmp_path: Path) -> None:
    alone = executable(tmp_path / "other" / "bin", "pmd")

    assert find_pmd({"PATH": str(alone)}) is None


def test_the_sources_come_in_the_order_of_their_names(tmp_path: Path) -> None:
    for path in ("b/Z.java", "a/Y.java", "a/X.java", "skip/W.java", "Top.java"):
        java_file(tmp_path, path)

    assert own.sources(tmp_path, frozenset({"skip"})) == (
        "Top.java", "a/X.java", "a/Y.java", "b/Z.java"
    )  # fmt: skip
