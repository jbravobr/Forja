"""The report of PIT (``mutations.xml``): every mutant it ran, in what line, and what the tests
did about it. The lines of the report are the ones PIT 1.30.2 wrote in a real run."""

from pathlib import Path

import pytest

from forja.core.reports import MutantStatus, ReportFormat, ToolMutant
from forja.core.reports.readers import read_mutants
from forja.core.reports.reading import MAX_LINE, ReportError

MATH = "org.pitest.mutationtest.engine.gregor.mutators.MathMutator"
SENTENCE = "Replaced integer subtraction with addition"


def mutation(
    status: str = "SURVIVED",
    *,
    owner: str = "com.acme.Calc",
    line: str = "17",
    mutator: str = MATH,
    index: str = "<index>5</index>",
    description: str = SENTENCE,
    source: str = "Calc.java",
) -> str:
    return (
        f"<mutation detected='false' status='{status}' numberOfTestsRun='1'>"
        f"<sourceFile>{source}</sourceFile><mutatedClass>{owner}</mutatedClass>"
        "<mutatedMethod>sub</mutatedMethod><methodDescription>(II)I</methodDescription>"
        f"<lineNumber>{line}</lineNumber><mutator>{mutator}</mutator>"
        f"<indexes>{index}</indexes><blocks><block>0</block></blocks><killingTest/>"
        f"<description>{description}</description></mutation>\n"
    )


def report(*mutations: str) -> str:
    head = '<?xml version="1.0" encoding="UTF-8"?>\n<mutations partial="true">\n'
    return head + "".join(mutations) + "</mutations>\n"


def read(text: str, root: Path) -> tuple[ToolMutant, ...]:
    return read_mutants(ReportFormat.PIT_XML, text, root, ("src/main/java",))


@pytest.fixture
def project(tmp_path: Path) -> Path:
    file = tmp_path / "src" / "main" / "java" / "com" / "acme" / "Calc.java"
    file.parent.mkdir(parents=True)
    file.write_text("package com.acme;\n", encoding="utf-8")
    return tmp_path


def test_a_mutant_is_read_with_its_file_its_line_its_mutator_and_its_status(
    project: Path,
) -> None:
    """The file comes from the package of the class and the name of the source file, under the
    source root; the mutator loses its package; the index stands where a column would."""
    assert read(report(mutation()), project) == (
        ToolMutant(
            "src/main/java/com/acme/Calc.java",
            17,
            6,
            17,
            6,
            "MathMutator",
            SENTENCE,
            MutantStatus.SURVIVED,
        ),
    )


@pytest.mark.parametrize(
    ("status", "read_as"),
    [
        ("KILLED", MutantStatus.KILLED),
        ("SURVIVED", MutantStatus.SURVIVED),
        ("NO_COVERAGE", MutantStatus.UNCOVERED),
        ("TIMED_OUT", MutantStatus.TIMEOUT),
    ],
)
def test_each_verdict_of_the_tests_has_its_status(
    project: Path, status: str, read_as: MutantStatus
) -> None:
    (found,) = read(report(mutation(status)), project)

    assert found.status is read_as


@pytest.mark.parametrize("status", ["NON_VIABLE", "MEMORY_ERROR", "RUN_ERROR", "NOT_STARTED"])
def test_a_status_that_is_no_verdict_of_the_tests_leaves_the_mutant_out(
    project: Path, status: str
) -> None:
    found = read(report(mutation(status), mutation("KILLED")), project)

    assert [m.status for m in found] == [MutantStatus.KILLED]


def test_a_class_written_inside_another_is_of_the_file_of_the_outer_one(project: Path) -> None:
    (found,) = read(report(mutation(owner="com.acme.Calc$Inner$1")), project)

    assert found.file == "src/main/java/com/acme/Calc.java"


def test_a_class_of_no_package_is_named_by_its_file_alone(tmp_path: Path) -> None:
    (found,) = read(report(mutation(owner="Calc")), tmp_path)

    assert found.file == "Calc.java"


def test_the_variant_of_a_mutator_stays_in_its_name(project: Path) -> None:
    mutator = "org.pitest.mutationtest.engine.gregor.mutators.RemoveConditionalMutator_ORDER_ELSE"
    (found,) = read(report(mutation(mutator=mutator)), project)

    assert found.operator == "RemoveConditionalMutator_ORDER_ELSE"


def test_the_mutants_of_a_line_come_in_the_order_of_their_instructions(project: Path) -> None:
    late, early = mutation(index="<index>23</index>"), mutation(index="<index>21</index>")

    assert [m.column for m in read(report(late, early), project)] == [22, 24]


def test_a_mutant_with_no_index_still_has_a_place(project: Path) -> None:
    (found,) = read(report(mutation(index="")), project)

    assert (found.column, found.end_column) == (1, 1)


def test_code_the_compiler_made_which_has_no_line_is_left_out(project: Path) -> None:
    assert read(report(mutation(line="0")), project) == ()


@pytest.mark.parametrize("line", [1, MAX_LINE])
def test_the_first_line_and_the_last_a_file_may_have_are_read(project: Path, line: int) -> None:
    (found,) = read(report(mutation(line=str(line))), project)

    assert found.line == line


def test_what_xml_escapes_is_read_as_it_was_written(project: Path) -> None:
    (found,) = read(
        report(mutation(description="removed call to java/util/ArrayList::&lt;init&gt;")), project
    )

    assert found.replacement == "removed call to java/util/ArrayList::<init>"


def test_a_report_with_no_mutant_is_an_empty_one(project: Path) -> None:
    assert read(report(), project) == ()


@pytest.mark.parametrize(
    "text",
    [
        "not xml",
        "<report/>",
        report(mutation(line="x")),
        report(mutation(line=str(MAX_LINE + 1))),
        report(mutation(description="")),
        report(mutation(mutator="")),
        report(mutation(owner="")),
        report(mutation(source="")),
        report(mutation(index="<index>x</index>")),
        report(mutation(source="../../../etc/passwd")),
        '<!DOCTYPE m [<!ENTITY a "b">]>' + report(mutation()),
    ],
)
def test_a_report_that_is_not_what_pit_writes_is_refused(project: Path, text: str) -> None:
    with pytest.raises(ReportError):
        read(text, project)
