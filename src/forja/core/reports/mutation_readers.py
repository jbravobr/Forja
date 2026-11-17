"""Readers of what a mutation tool reports: every mutant it made, where, and what the tests did.

Two formats. The JSON of the ``mutation-testing-report-schema`` that the Stryker family writes
(StrykerJS, Stryker.NET): ``files`` maps each file, relative to the directory the tool ran in, to
its ``mutants``, each with the name of the operator, the text put in place of the code, the place
(lines and columns from one, the end exclusive) and the status. And the ``mutations.xml`` of PIT,
which names the class and the line of each mutant and no column (``read_pit_xml``).
"""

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
