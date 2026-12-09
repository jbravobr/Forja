"""Which mutants are made, where the Forja chooses them: one for a line, seven for a file.

The method is the one Google describes ("State of Mutation Testing at Google", section 3, and
"Mutation Testing", Google Testing Blog, 2021): a line gets at most one mutant, because the
mutants of one line nearly always live or die together, and a file at most seven. For a line the
operator families are shuffled and the first that can change the line makes its mutant.

The shuffle is drawn from a seed and from the text of the line, not from a counter: the same run
draws the same mutant for a line whatever moved around it, so the mutant the test author was told
of is the one judged again after the answer, and a run taken up again draws what it drew before.
"""

import hashlib
from collections.abc import Sequence

from forja.mutation.model import Site

PER_FILE = 7
FAMILIES = ("AOR", "LCR", "ROR", "UOI", "SBR")


def _draw(seed: str, *parts: str) -> bytes:
    return hashlib.sha256("\0".join((seed, *parts)).encode("utf-8")).digest()


def _line_text(lines: Sequence[str], number: int) -> str:
    return lines[number - 1].strip()


def _of_line(sites: Sequence[Site], seed: str, path: str, text: str) -> Site:
    """The one site of a line: the first, in the order of the file, of the first family drawn
    that has a site there."""
    order = sorted(FAMILIES, key=lambda family: _draw(seed, path, text, family))
    family = next(family for family in order if any(site.family == family for site in sites))
    return next(site for site in sites if site.family == family)


def one_for_each_place(sites: Sequence[Site], source: str, path: str, seed: str) -> list[Site]:
    """Where a tool can make more than one mutant of the same piece of code in the same family
    (``+`` made ``-``, ``*`` or ``/``), one of them, drawn as the mutant of a line is: from the
    seed and the text of the line. The sites come back in the order they were given in."""
    lines = source.split("\n")
    places: dict[tuple[int, int, str | None], list[Site]] = {}
    for site in sites:
        places.setdefault((site.start, site.end, site.family), []).append(site)
    return [
        min(
            found,
            key=lambda site: _draw(seed, path, _line_text(lines, site.line), "change", site.mutant),
        )
        for found in places.values()
    ]


def choose(sites: Sequence[Site], source: str, path: str, seed: str) -> list[Site]:
    """Of ``sites`` (the candidates of the file ``path``, whose text is ``source``), one for each
    line and no more than ``PER_FILE`` in all, in the order of the file. A site of no operator
    family is no candidate."""
    lines = source.split("\n")  # as the parser counts them: a site is always on one of these
    by_line: dict[int, list[Site]] = {}
    for site in sorted(sites, key=lambda site: (site.line, site.start, site.end)):
        if site.family is not None:
            by_line.setdefault(site.line, []).append(site)
    picked = {
        number: _of_line(found, seed, path, _line_text(lines, number))
        for number, found in by_line.items()
    }
    kept = sorted(
        picked,
        key=lambda number: (_draw(seed, path, _line_text(lines, number), "line"), number),
    )[:PER_FILE]
    return [picked[number] for number in sorted(kept)]
