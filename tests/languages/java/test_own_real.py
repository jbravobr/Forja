"""The format and the lint of a Java project that declares neither, for real: google-java-format
and PMD as the Forja installs them, on a Maven project and on a Gradle one.

Needs both tools on the PATH (``forja instalar`` puts them in the Forja's folder) and a JDK; the
tests are skipped without them. Neither tool goes through the build tool, so nothing is downloaded.
"""

import os
from pathlib import Path

import pytest

from forja.core.adapters import CommandPlan, Operation, OperationRequest, Parsed, ToolOutput
from forja.languages.java import JavaAdapter
from forja.languages.java.own import find_google_java_format, find_pmd
from tests.cli.test_facade import run_facade
from tests.languages.java import test_probe_runs as probe
from tests.languages.java.test_probe_runs import PRODUCTION

tool = probe.either_tool  # Maven, then Gradle
project = probe.project

pytestmark = [
    pytest.mark.slow,
    pytest.mark.skipif(
        find_google_java_format() is None or find_pmd() is None,
        reason="google-java-format and PMD are not installed",
    ),
]

SUM_TEST = "src/test/java/com/acme/SumTest.java"  # its imports are out of order
UNUSED = "src/main/java/com/acme/Unused.java"
WITH_AN_UNUSED_FIELD = (
    "package com.acme;\n\npublic class Unused {\n  private int left;\n\n"
    "  public int one() {\n    return 1;\n  }\n}\n"
)
NOT_JAVA = "package com.acme;\n\npublic class Broken {\n  int f( {\n}\n"


@pytest.fixture
def java(project: Path, tmp_path: Path) -> JavaAdapter:
    adapter = JavaAdapter(
        google_java_format=find_google_java_format(), pmd=find_pmd(), cache_dir=tmp_path / "cache"
    )
    adapter.detect(project)
    return adapter


def measured(
    java: JavaAdapter, operation: Operation, root: Path, log: Path, **request: object
) -> list[tuple[str, str, object]]:
    """The operation run as the adapter plans it and read as the adapter reads it."""
    plan = java.plan(operation, OperationRequest(root=root, **request))  # type: ignore[arg-type]
    assert isinstance(plan, CommandPlan), plan
    done = probe.run(plan)
    log.write_text(done.stdout, encoding="utf-8")
    parsed = java.parse(operation, ToolOutput(done.returncode, log, root))
    assert isinstance(parsed, Parsed), (parsed, done.stdout)
    return [(draft.measurement, draft.target.id, draft.value) for draft in parsed.drafts]


def test_a_file_out_of_the_format_is_named_and_the_formatter_puts_it_right(
    java: JavaAdapter, project: Path, tmp_path: Path
) -> None:
    log = tmp_path / "format.txt"
    files = (PRODUCTION, SUM_TEST)

    before = measured(java, Operation.FORMAT, project, log, files=files, check_only=True)

    assert before == [("format.unformatted", SUM_TEST, 1)]

    plan = java.plan(Operation.FORMAT, OperationRequest(root=project))  # the whole project
    assert isinstance(plan, CommandPlan)
    assert probe.run(plan).returncode == 0

    assert measured(java, Operation.FORMAT, project, log, files=files, check_only=True) == []
    text = (project / SUM_TEST).read_text(encoding="utf-8")
    assert text.index("api.Test;") < text.index("params.ParameterizedTest;")


def test_a_file_named_like_an_option_is_checked_as_a_file_and_left_as_it_was(
    java: JavaAdapter, project: Path, tmp_path: Path
) -> None:
    unformatted = "class A {int f( ) {return 1 ;}}\n"
    for name in ("--replace.java", "@options.java"):
        (project / name).write_text(unformatted, encoding="utf-8", newline="\n")
    files = ("--replace.java", "@options.java", PRODUCTION)

    found = measured(
        java, Operation.FORMAT, project, tmp_path / "f.txt", files=files, check_only=True
    )

    assert found == [
        ("format.unformatted", "--replace.java", 1),
        ("format.unformatted", "@options.java", 1),
    ]
    assert (project / "--replace.java").read_text(encoding="utf-8") == unformatted


def test_a_file_that_is_not_java_is_said_not_to_parse(
    java: JavaAdapter, project: Path, tmp_path: Path
) -> None:
    broken = "src/main/java/com/acme/Broken.java"
    (project / broken).write_text(NOT_JAVA, encoding="utf-8", newline="\n")

    found = measured(
        java, Operation.FORMAT, project, tmp_path / "f.txt", files=(broken,), check_only=True
    )

    assert found == [("format.invalid_syntax", broken, 1)]


def test_pmd_counts_what_it_finds_in_the_files_it_is_given_and_in_the_whole_project(
    java: JavaAdapter, project: Path, tmp_path: Path
) -> None:
    (project / UNUSED).write_text(WITH_AN_UNUSED_FIELD, encoding="utf-8", newline="\n")
    made = project / ("target" if (project / "pom.xml").is_file() else "build") / "gen"
    made.mkdir(parents=True)
    (made / "Unused.java").write_text(WITH_AN_UNUSED_FIELD, encoding="utf-8", newline="\n")
    log = tmp_path / "lint.txt"

    one = measured(java, Operation.LINT, project, log, files=(UNUSED,))
    whole = measured(java, Operation.LINT, project, log)

    assert one == [("lint.pmd.UnusedPrivateField", UNUSED, 1)]
    assert ("lint.pmd.UnusedPrivateField", UNUSED, 1) in whole
    assert all(target.startswith("src/") for _, target, _ in whole)  # nothing a build wrote


def test_a_file_pmd_cannot_read_is_a_finding_of_its_own(
    java: JavaAdapter, project: Path, tmp_path: Path
) -> None:
    broken = "src/main/java/com/acme/Broken.java"
    (project / broken).write_text(NOT_JAVA, encoding="utf-8", newline="\n")

    found = measured(java, Operation.LINT, project, tmp_path / "lint.txt", files=(broken,))

    assert found == [("lint.pmd.ParseException", broken, 1)]


def test_the_agent_sees_what_pmd_finds_in_a_project_that_declares_no_linter(
    project: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    (project / UNUSED).write_text(WITH_AN_UNUSED_FIELD, encoding="utf-8", newline="\n")

    assert run_facade(["lint"], project, dict(os.environ)) == 1

    assert f"{UNUSED}: pmd.UnusedPrivateField (1)" in capsys.readouterr().out.splitlines()
