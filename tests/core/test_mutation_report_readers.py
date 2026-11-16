"""The report of a mutation tool: every mutant it ran, where, and what the tests did about it."""

import json
from pathlib import Path
from typing import Any

import pytest

from forja.core.reports import MutantStatus, ReportFormat, ToolMutant
from forja.core.reports.readers import read_mutants
from forja.core.reports.reading import MAX_LINE, ReportError

ELEMENTS = ReportFormat.MUTATION_ELEMENTS_JSON


def mutant(status: str = "Survived", **changes: Any) -> dict[str, Any]:
    entry: dict[str, Any] = {
        "id": "1",
        "mutatorName": "ArithmeticOperator",
        "replacement": "a + b",
        "status": status,
        "location": {"start": {"line": 6, "column": 10}, "end": {"line": 6, "column": 15}},
    }
    return {**entry, **changes}


def report(files: dict[str, list[dict[str, Any]]]) -> str:
    document = {
        "schemaVersion": "1.0",
        "thresholds": {"high": 80, "low": 60},
        "files": {
            name: {"language": "typescript", "source": "", "mutants": mutants}
            for name, mutants in files.items()
        },
    }
    return json.dumps(document)


def read(text: str, root: Path) -> tuple[ToolMutant, ...]:
    return read_mutants(ELEMENTS, text, root)


def test_a_mutant_is_read_with_its_place_its_operator_and_its_status(tmp_path: Path) -> None:
    found = read(report({"src/calc.ts": [mutant()]}), tmp_path)

    assert found == (
        ToolMutant(
            "src/calc.ts", 6, 10, 6, 15, "ArithmeticOperator", "a + b", MutantStatus.SURVIVED
        ),
    )


@pytest.mark.parametrize(
    ("status", "read_as"),
    [
        ("Killed", MutantStatus.KILLED),
        ("Survived", MutantStatus.SURVIVED),
        ("NoCoverage", MutantStatus.UNCOVERED),
        ("Timeout", MutantStatus.TIMEOUT),
    ],
)
def test_each_verdict_of_the_tests_has_its_status(
    tmp_path: Path, status: str, read_as: MutantStatus
) -> None:
    (found,) = read(report({"calc.ts": [mutant(status)]}), tmp_path)

    assert found.status is read_as


@pytest.mark.parametrize("status", ["CompileError", "RuntimeError", "Ignored", "Pending", "New"])
def test_a_status_that_is_no_verdict_of_the_tests_leaves_the_mutant_out(
    tmp_path: Path, status: str
) -> None:
    assert read(report({"calc.ts": [mutant(status), mutant("Killed")]}), tmp_path) == (
        ToolMutant("calc.ts", 6, 10, 6, 15, "ArithmeticOperator", "a + b", MutantStatus.KILLED),
    )


def test_the_mutants_come_in_the_order_of_the_files_and_of_the_places(tmp_path: Path) -> None:
    later = {"start": {"line": 9, "column": 3}, "end": {"line": 9, "column": 8}}
    block = {"start": {"line": 6, "column": 2}, "end": {"line": 8, "column": 2}}
    text = report(
        {
            "b.ts": [mutant()],
            "a.ts": [mutant(location=later), mutant(), mutant(location=block)],
        }
    )

    found = read(text, tmp_path)

    assert [(m.file, m.line, m.column) for m in found] == [
        ("a.ts", 6, 2),
        ("a.ts", 6, 10),
        ("a.ts", 9, 3),
        ("b.ts", 6, 10),
    ]


def test_a_file_the_tool_named_whole_is_named_as_the_repository_names_it(tmp_path: Path) -> None:
    whole = str(tmp_path / "src" / "calc.ts")

    (found,) = read(report({whole: [mutant()]}), tmp_path)

    assert found.file == "src/calc.ts"


def test_a_mutant_with_no_text_in_its_place_is_read(tmp_path: Path) -> None:
    entry = mutant()
    del entry["replacement"]

    (found,) = read(report({"calc.ts": [entry]}), tmp_path)

    assert found.replacement == ""


@pytest.mark.parametrize(
    "text",
    [
        "not json",
        "[]",
        '{"files": []}',
        '{"files": {"calc.ts": {}}}',
        '{"files": {"calc.ts": {"mutants": [3]}}}',
        report({"../out.ts": [mutant()]}),
        report({"calc.ts": [mutant(location=None)]}),
        report({"calc.ts": [mutant(location={"start": {"line": 6, "column": 10}})]}),
        report({"calc.ts": [mutant(location={"start": {"line": 0, "column": 1}, "end": {}})]}),
        report({"calc.ts": [mutant(mutatorName="")]}),
        report({"calc.ts": [mutant(mutatorName=7)]}),
        report({"calc.ts": [mutant(replacement=7)]}),
        report(
            {
                "calc.ts": [
                    mutant(
                        location={
                            "start": {"line": 6, "column": 10},
                            "end": {"line": 5, "column": 1},
                        }
                    )
                ]
            }
        ),
    ],
)
def test_a_report_that_is_not_what_the_schema_says_is_refused(tmp_path: Path, text: str) -> None:
    with pytest.raises(ReportError):
        read(text, tmp_path)


def place(line: int, column: int, end_line: int, end_column: int) -> dict[str, Any]:
    return {
        "start": {"line": line, "column": column},
        "end": {"line": end_line, "column": end_column},
    }


def test_a_mutant_at_the_very_start_of_a_file_and_one_at_the_last_line_there_can_be_are_read(
    tmp_path: Path,
) -> None:
    first, last = place(1, 1, 1, 4), place(MAX_LINE, 1, MAX_LINE, 4)

    found = read(report({"calc.ts": [mutant(location=first), mutant(location=last)]}), tmp_path)

    assert [(m.line, m.column, m.end_line, m.end_column) for m in found] == [
        (1, 1, 1, 4),
        (MAX_LINE, 1, MAX_LINE, 4),
    ]


@pytest.mark.parametrize(
    "location",
    [
        place(MAX_LINE + 1, 1, MAX_LINE + 1, 4),  # no file has that many lines
        place(6, 1, MAX_LINE + 1, 4),
        place(0, 1, 1, 4),  # lines and columns start at one
        place(6, 0, 6, 4),
        place(6, 3, 7, 0),
    ],
)
def test_a_place_that_no_file_has_is_refused(tmp_path: Path, location: dict[str, Any]) -> None:
    with pytest.raises(ReportError):
        read(report({"calc.ts": [mutant(location=location)]}), tmp_path)


def test_a_format_of_coverage_is_no_report_of_mutants(tmp_path: Path) -> None:
    with pytest.raises(ReportError, match="not a mutation format"):
        read_mutants(ReportFormat.ISTANBUL_JSON, "{}", tmp_path)
