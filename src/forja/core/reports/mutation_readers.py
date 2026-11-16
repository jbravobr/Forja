"""Readers of what a mutation tool reports: every mutant it made, where, and what the tests did.

One format so far, the JSON of the ``mutation-testing-report-schema`` that the Stryker family
writes (StrykerJS, Stryker.NET): ``files`` maps each file, relative to the directory the tool ran
in, to its ``mutants``, each with the name of the operator, the text put in place of the code, the
place (lines and columns from one, the end exclusive) and the status.
"""

from collections.abc import Sequence
from pathlib import Path

from forja.core.reports.models import MutantStatus, ToolMutant
from forja.core.reports.reading import MAX_LINE, ReportError, load_json, number, resolve_path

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
