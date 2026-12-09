"""What ``cosmic-ray dump`` prints of a session: every mutant it can make, the name it runs each
one by and, once it ran, what the tests did. The lines are the ones cosmic-ray 8.9.0 wrote in a
real run."""

import json
from pathlib import Path
from typing import Any

import pytest

from forja.core.reports import MutantStatus, ReportFormat, ToolMutant
from forja.core.reports.readers import read_mutants
from forja.core.reports.reading import MAX_LINE, ReportError

NAME = "f826e779e91a40998739540744bb932b"
ADD_SUB = "core/ReplaceBinaryOperator_Add_Sub"


def item(name: str = NAME, **changes: Any) -> dict[str, Any]:
    mutation: dict[str, Any] = {
        "module_path": "src\\sample\\mod.py",  # as cosmic-ray writes it on Windows
        "operator_name": ADD_SUB,
        "occurrence": 0,
        "start_pos": [7, 13],
        "end_pos": [7, 14],
        "operator_args": {},
        "definition_name": "add",
    }
    return {"job_id": name, "mutations": [{**mutation, **changes}]}


def result(test: str | None = "survived", worker: str = "normal", output: str = "1 passed") -> Any:
    return {"worker_outcome": worker, "output": output, "test_outcome": test, "diff": "--- a"}


def line(work: Any = None, outcome: Any = None) -> str:
    return json.dumps([item() if work is None else work, outcome])


def read(text: str, root: Path) -> tuple[ToolMutant, ...]:
    return read_mutants(ReportFormat.COSMIC_RAY_JSON, text, root)


def test_a_mutant_that_did_not_run_is_read_with_its_place_its_operator_and_its_name(
    tmp_path: Path,
) -> None:
    found = read(line() + "\n", tmp_path)

    # the line from one as cosmic-ray counts it, and the column made to start at one
    assert found == (
        ToolMutant("src/sample/mod.py", 7, 14, 7, 15, ADD_SUB, "", MutantStatus.PENDING, NAME),
    )


@pytest.mark.parametrize(
    ("outcome", "read_as"),
    [
        (result("survived"), MutantStatus.SURVIVED),
        (result("killed", output="1 failed"), MutantStatus.KILLED),
        # what cosmic-ray writes when it stopped the tests for running too long
        (result("killed", output="timeout"), MutantStatus.TIMEOUT),
    ],
)
def test_a_mutant_that_ran_has_what_the_tests_did(
    tmp_path: Path, outcome: Any, read_as: MutantStatus
) -> None:
    (found,) = read(line(outcome=outcome), tmp_path)

    assert found.status is read_as


@pytest.mark.parametrize(
    "outcome",
    [
        result(None, worker="skipped"),  # the Forja told cosmic-ray not to run it
        result("incompetent"),  # the test command could not start
        result("incompetent", worker="exception"),
        result(None, worker="no-test"),
        result(None, worker="abnormal"),
    ],
)
def test_a_mutant_with_no_verdict_of_the_tests_is_left_out(tmp_path: Path, outcome: Any) -> None:
    assert read(line(outcome=outcome), tmp_path) == ()


def test_the_two_mutants_of_a_number_say_which_is_one_more_and_which_one_less(
    tmp_path: Path,
) -> None:
    number = "core/NumberReplacer"
    lines = [
        line(item("a" * 32, operator_name=number, occurrence=occurrence))
        for occurrence in (0, 1, 2, 3)
    ]

    found = read("\n".join(lines), tmp_path)

    assert [m.replacement for m in found] == ["+1", "-1", "+1", "-1"]


def test_the_mutants_come_in_the_order_of_the_files_and_of_the_places(tmp_path: Path) -> None:
    lines = [
        line(item("c" * 32, start_pos=[9, 4], end_pos=[9, 5])),
        line(item("b" * 32, module_path="src/sample/a.py")),
        line(item("a" * 32, start_pos=[2, 0], end_pos=[2, 1])),
        "",  # the empty line a dump ends with
    ]

    found = read("\n".join(lines), tmp_path)

    assert [(m.file, m.line, m.id[0]) for m in found] == [
        ("src/sample/a.py", 7, "b"),
        ("src/sample/mod.py", 2, "a"),
        ("src/sample/mod.py", 9, "c"),
    ]


def test_a_mutant_of_several_lines_keeps_where_it_ends(tmp_path: Path) -> None:
    (found,) = read(line(item(start_pos=[3, 7], end_pos=[5, 0])), tmp_path)

    assert (found.line, found.column, found.end_line, found.end_column) == (3, 8, 5, 1)


@pytest.mark.parametrize(
    "text",
    [
        "not json",
        json.dumps({"job_id": NAME}),  # no list of the item and its result
        json.dumps([item()]),
        json.dumps([item(), "killed"]),
        json.dumps([{"job_id": NAME, "mutations": []}, None]),  # the baseline of cosmic-ray
        json.dumps([{"job_id": NAME, "mutations": [item()["mutations"][0]] * 2}, None]),
        line(item(name="")),
        line(item(name="../../x")),  # the name goes back to cosmic-ray on a command line
        line(item(name="--verbosity=DEBUG")),
        line({"job_id": 7, "mutations": item()["mutations"]}),
        line(item(operator_name="")),
        line(item(operator_name=None)),
        line(item(module_path=None)),
        line(item(module_path="../outside.py")),
        line(item(module_path="//server/share/mod.py")),
        line(item(start_pos=[7])),
        line(item(start_pos="7:13")),
        line(item(start_pos=[7, -1])),
        line(item(start_pos=[0, 3])),
        line(item(start_pos=[MAX_LINE + 1, 0], end_pos=[MAX_LINE + 1, 1])),
        line(item(end_pos=[6, 0])),  # it ends before it starts
        line(item(operator_name="core/NumberReplacer", occurrence="first")),
    ],
)
def test_a_dump_that_does_not_hold_is_refused(tmp_path: Path, text: str) -> None:
    with pytest.raises(ReportError):
        read(text, tmp_path)


@pytest.mark.parametrize(
    ("text", "said"),
    [
        (json.dumps([item()]), "a line that is not a mutant and its result"),
        (json.dumps(["x", None]), "a line that is not a mutant and its result"),
        (line(item(start_pos=[7])), "the start of a mutant is not a position"),
        (line(item(end_pos="7:13")), "the end of a mutant is not a position"),
        (line(item(operator_name="")), "without the name of its operator or without its file"),
        (line(item(module_path=None)), "without the name of its operator or without its file"),
    ],
)
def test_what_does_not_hold_in_a_dump_is_said(tmp_path: Path, text: str, said: str) -> None:
    with pytest.raises(ReportError, match=said):
        read(text, tmp_path)


def test_the_last_line_a_file_may_have_is_still_a_line(tmp_path: Path) -> None:
    (found,) = read(line(item(start_pos=[MAX_LINE, 0], end_pos=[MAX_LINE, 1])), tmp_path)

    assert found.line == MAX_LINE


def test_an_empty_dump_has_no_mutant(tmp_path: Path) -> None:
    assert read("", tmp_path) == ()
    assert read("\n\n", tmp_path) == ()
