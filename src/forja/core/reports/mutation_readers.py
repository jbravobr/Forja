"""Readers of what a mutation tool reports: every mutant it made, where, and what the tests did.

Three formats. The JSON of the ``mutation-testing-report-schema`` that the Stryker family writes
(StrykerJS, Stryker.NET): ``files`` maps each file, relative to the directory the tool ran in, to
its ``mutants``, each with the name of the operator, the text put in place of the code, the place
(lines and columns from one, the end exclusive) and the status. The ``mutations.xml`` of PIT,
which names the class and the line of each mutant and no column (``read_pit_xml``). And what
``cosmic-ray dump`` prints of a session: every mutant cosmic-ray can make, each with the name it
is told to run by and, once it ran, what the tests did (``read_cosmic_ray_json``).
"""

import json
import re
import xml.etree.ElementTree as ET
from collections.abc import Sequence
from pathlib import Path

from forja.core.reports.models import MutantStatus, ToolMutant
from forja.core.reports.reading import (
    MAX_LINE,
    ReportError,
    load_json,
    load_xml,
    number,
    resolve_path,
)

# What the tests did, by the status the schema gives. A status that is not here is no verdict on
# the tests (a mutant that did not compile or broke the run, one the tool was told to ignore, one
# that never ran), and its mutant is left out.
_ELEMENTS_STATUS = {
    "Killed": MutantStatus.KILLED,
    "Survived": MutantStatus.SURVIVED,
    "NoCoverage": MutantStatus.UNCOVERED,
    "Timeout": MutantStatus.TIMEOUT,
}


def _position(place: object, what: str) -> tuple[int, int]:
    if not isinstance(place, dict):
        raise ReportError(f"{what} is not a position")
    line, column = number(place.get("line"), f"{what} line"), number(place.get("column"), what)
    if line > MAX_LINE:  # that lines and columns start at one is for the mutant itself to say
        raise ReportError(f"{what} is out of range")
    return line, column


def _mutant(file: str, entry: object) -> ToolMutant | None:
    if not isinstance(entry, dict):
        raise ReportError("a mutant that is not an object")
    status = _ELEMENTS_STATUS.get(str(entry.get("status")))
    if status is None:
        return None
    location = entry.get("location")
    if not isinstance(location, dict):
        raise ReportError("a mutant without its location")
    line, column = _position(location.get("start"), "the start of a mutant")
    end_line, end_column = _position(location.get("end"), "the end of a mutant")
    operator, replacement = entry.get("mutatorName"), entry.get("replacement", "")
    if not isinstance(operator, str) or not operator or not isinstance(replacement, str):
        raise ReportError("a mutant without the name of its operator or with no text")
    return ToolMutant(file, line, column, end_line, end_column, operator, replacement, status)


def read_mutation_elements_json(
    text: str, root: Path, source_roots: Sequence[str] = ()
) -> tuple[ToolMutant, ...]:
    document = load_json(text)
    files = document.get("files") if isinstance(document, dict) else None
    if not isinstance(files, dict):
        raise ReportError("no files in the mutation report")
    found: list[ToolMutant] = []
    for name, entry in files.items():
        mutants = entry.get("mutants") if isinstance(entry, dict) else None
        if not isinstance(mutants, list):
            raise ReportError(f"no mutants for {name!r}")
        file = resolve_path(str(name), root, source_roots)
        found += [m for m in (_mutant(file, mutant) for mutant in mutants) if m is not None]
    return tuple(sorted(found, key=lambda m: (m.file, m.line, m.column, m.end_line, m.end_column)))


# What the tests did, by the status PIT gives. The others are no verdict on the tests: a mutant
# the JVM refused, one that ran out of memory, a run that broke.
_PIT_STATUS = {
    "KILLED": MutantStatus.KILLED,
    "SURVIVED": MutantStatus.SURVIVED,
    "NO_COVERAGE": MutantStatus.UNCOVERED,
    "TIMED_OUT": MutantStatus.TIMEOUT,
}


def _pit_text(entry: ET.Element, tag: str) -> str:
    text = (entry.findtext(tag) or "").strip()
    if not text:
        raise ReportError(f"a mutant without its {tag}")
    return text


def _pit_mutant(entry: ET.Element, root: Path, source_roots: Sequence[str]) -> ToolMutant | None:
    status = _PIT_STATUS.get(entry.get("status") or "")
    line = number(_pit_text(entry, "lineNumber"), "the line of a mutant")
    if line > MAX_LINE:
        raise ReportError("the line of a mutant is out of range")
    if status is None or line < 1:  # code the compiler made has no line of the source
        return None
    # the class is named with its package and the file without its folder: the two give the path
    package = _pit_text(entry, "mutatedClass").rpartition(".")[0].replace(".", "/")
    name = f"{package}/{_pit_text(entry, 'sourceFile')}".strip("/")
    index = entry.findtext("indexes/index")
    place = 1 + (number(index, "the index of a mutant") if index else 0)
    return ToolMutant(
        resolve_path(name, root, source_roots),
        line,
        place,
        line,
        place,
        _pit_text(entry, "mutator").rpartition(".")[2],
        _pit_text(entry, "description"),
        status,
    )


def read_pit_xml(text: str, root: Path, source_roots: Sequence[str] = ()) -> tuple[ToolMutant, ...]:
    """PIT: ``<mutations><mutation status><sourceFile/><mutatedClass/><lineNumber/><mutator/>
    <indexes><index/></indexes><description/>``. PIT changes the compiled class, so a mutant has a
    line and no column: where the others have a column it has the index of the instruction, which
    only puts the mutants of a line in order, and it starts and ends in the same place. Its
    operator is the name of the class of the mutator, without the package, and its replacement is
    the sentence PIT describes the change with."""
    tree = load_xml(text)
    if tree.tag != "mutations":
        raise ReportError("PIT XML must start with <mutations>")
    found = [_pit_mutant(entry, root, source_roots) for entry in tree.iter("mutation")]
    return tuple(
        sorted(
            (m for m in found if m is not None),
            key=lambda m: (m.file, m.line, m.column, m.operator, m.replacement),
        )
    )


# -- cosmic-ray ----------------------------------------------------------------------------------

# What the tests did, by the outcome cosmic-ray gives a mutant that ran. ``incompetent`` is no
# verdict on the tests: the test command could not be started.
_COSMIC_RAY_TESTS = {"survived": MutantStatus.SURVIVED, "killed": MutantStatus.KILLED}
# what cosmic-ray writes in place of the output of the tests it stopped for running too long
_COSMIC_RAY_TIMEOUT = "timeout"
# the name cosmic-ray gives a mutant: it goes back to it on a command line
_COSMIC_RAY_ID = re.compile(r"[0-9a-f]{1,64}")
# the operator that makes two mutants of the same number, one after the other: the number plus
# one, and the number minus one
_COSMIC_RAY_NUMBER = "core/NumberReplacer"


def _cosmic_ray_status(result: object) -> MutantStatus | None:
    """What a session says of a mutant: nothing yet, what the tests did, or ``None`` when there
    is no verdict (it was skipped, the tool broke, the tests could not start)."""
    if result is None:
        return MutantStatus.PENDING
    if not isinstance(result, dict):
        raise ReportError("a result that is not an object")
    if result.get("worker_outcome") != "normal":
        return None
    outcome = result.get("test_outcome")
    if outcome == "killed" and result.get("output") == _COSMIC_RAY_TIMEOUT:
        return MutantStatus.TIMEOUT
    return _COSMIC_RAY_TESTS.get(str(outcome))


def _cosmic_ray_position(place: object, what: str) -> tuple[int, int]:
    """A line from one and a column from zero, as cosmic-ray counts them, with the column made
    to start at one."""
    if not isinstance(place, list) or len(place) != 2:
        raise ReportError(f"{what} is not a position")
    line, column = number(place[0], f"{what} line"), number(place[1], what)
    if line > MAX_LINE:
        raise ReportError(f"{what} is out of range")
    return line, column + 1


def _cosmic_ray_mutant(entry: object, root: Path, source_roots: Sequence[str]) -> ToolMutant | None:
    if not isinstance(entry, list) or len(entry) != 2 or not isinstance(entry[0], dict):
        raise ReportError("a line that is not a mutant and its result")
    item, result = entry
    mutations = item.get("mutations")
    if not isinstance(mutations, list) or len(mutations) != 1 or not isinstance(mutations[0], dict):
        raise ReportError("a work item that is not one mutation")
    status = _cosmic_ray_status(result)
    if status is None:
        return None
    mutation = mutations[0]
    name, operator = item.get("job_id"), mutation.get("operator_name")
    file = mutation.get("module_path")
    if not isinstance(name, str) or _COSMIC_RAY_ID.fullmatch(name) is None:
        raise ReportError("a mutant without the name cosmic-ray runs it by")
    if not isinstance(operator, str) or not operator or not isinstance(file, str):
        raise ReportError("a mutant without the name of its operator or without its file")
    line, column = _cosmic_ray_position(mutation.get("start_pos"), "the start of a mutant")
    end_line, end_column = _cosmic_ray_position(mutation.get("end_pos"), "the end of a mutant")
    replacement = ""
    if operator == _COSMIC_RAY_NUMBER:
        occurrence = number(mutation.get("occurrence"), "the occurrence of a mutant")
        replacement = "-1" if occurrence % 2 else "+1"
    return ToolMutant(
        resolve_path(file, root, source_roots),
        line,
        column,
        end_line,
        end_column,
        operator,
        replacement,
        status,
        name,
    )


def read_cosmic_ray_json(
    text: str, root: Path, source_roots: Sequence[str] = ()
) -> tuple[ToolMutant, ...]:
    """What ``cosmic-ray dump`` prints of a session: a line of JSON for each mutant, a list of
    the work item and its result, ``null`` for one that did not run yet. The work item has the
    name of the mutant (``job_id``) and one mutation: the file, relative to the directory
    cosmic-ray ran in, the name of the operator, which says the change, where the code that
    changes starts and ends (the line from one, the column from zero, the end exclusive) and the
    occurrence, the place of the mutant among the ones the operator makes in the file.

    A mutant that did not run yet is ``PENDING``. The replacement is empty, because the name of
    the operator says it, except for the number that is replaced: there it is ``+1`` or ``-1``,
    which the occurrence stands for."""
    found = []
    for line in text.splitlines():
        if line.strip():
            try:
                entry = json.loads(line)
            except ValueError as error:
                raise ReportError(f"not valid JSON: {error}") from None
            found.append(_cosmic_ray_mutant(entry, root, source_roots))
    return tuple(
        sorted(
            (m for m in found if m is not None),
            key=lambda m: (m.file, m.line, m.column, m.end_line, m.end_column, m.operator, m.id),
        )
    )
