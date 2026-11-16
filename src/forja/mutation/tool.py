"""The mutants a tool of the language made and ran by itself, judged by the method.

Where a tool runs the mutants (StrykerJS), it is told the lines of the attempt and runs every
mutant it can make that lies whole inside them. What is the Forja's is the same in every language,
and is applied here to what the tool reports: a mutant of no operator family of the method is not
looked at, a mutant in an arid node is no finding (``forja.mutation.arid``), and of the mutants
that live one is shown for a line and seven for a file (``forja.mutation.choice``), drawn as they
are where the Forja makes the mutants itself.

A mutant lives when every test that ran passed, and also when the tool found no test that reaches
it: the line is one a test runs, or the attempt would have been turned back for a line with no
test before any mutant ran, so the code is reached by the tests and the change is seen by none.
"""

from collections.abc import Callable, Iterable, Sequence

from tree_sitter import Node

from forja.core.reports.formats import ReportFormat
from forja.core.reports.models import MutantStatus, ToolMutant
from forja.mutation.arid import RULES, Arid
from forja.mutation.choice import choose
from forja.mutation.model import Site
from forja.mutation.sites import tree

ALIVE = frozenset({MutantStatus.SURVIVED, MutantStatus.UNCOVERED})

# The operators of the Stryker family, by the category of ``forja.mutation.model.FAMILIES`` each
# one belongs to. The ones that are not here are of no family of the method (the text of a string,
# the items of an array, the properties of an object, a regular expression, a method swapped for
# another, the optional chaining, the body of an arrow function): the tool is told not to make
# them, and one that shows up is not looked at.
STRYKER = {
    "ArithmeticOperator": "arithmetic",
    "AssignmentOperator": "arithmetic",
    "EqualityOperator": "comparison",
    "ConditionalExpression": "comparison",
    "LogicalOperator": "logical",
    "BooleanLiteral": "boolean",
    "UnaryOperator": "unary",
    "UpdateOperator": "unary",
    "BlockStatement": "block",
    "CallExpression": "statement",
}
_LOGICAL_ASSIGNMENTS = ("&&=", "||=", "??=")
_CASES = frozenset({"switch_case", "switch_default"})


def _stryker(operator: str, node: Node, original: str) -> str | None:
    category = STRYKER.get(operator)
    if operator == "AssignmentOperator" and any(sign in original for sign in _LOGICAL_ASSIGNMENTS):
        return "logical"
    if operator == "ConditionalExpression" and node.type in _CASES:
        return "block"  # the statements of a ``case`` taken out
    return category


# What says the category of a mutant, by the format of the report it came in.
CATEGORIES: dict[ReportFormat, Callable[[str, Node, str], str | None]] = {
    ReportFormat.MUTATION_ELEMENTS_JSON: _stryker,
}


def ranges(numbers: Iterable[int]) -> list[tuple[int, int]]:
    """The runs of lines that follow one another, as ``(first, last)``, in order."""
    found: list[tuple[int, int]] = []
    for number in sorted(set(numbers)):
        if found and number == found[-1][1] + 1:
            found[-1] = (found[-1][0], number)
        else:
            found.append((number, number))
    return found


def _offsets(source: str) -> list[int]:
    """The byte each line of ``source`` starts on, as the parser counts them."""
    starts, at = [], 0
    for line in source.split("\n"):
        starts.append(at)
        at += len(line.encode("utf-8")) + 1
    return starts


def _byte(source_lines: list[str], starts: list[int], line: int, column: int) -> int:
    text = source_lines[line - 1]
    return starts[line - 1] + len(text[: column - 1].encode("utf-8"))


def _one_line(text: str) -> str:
    first, _, rest = text.strip().partition("\n")
    return f"{first.rstrip()}{' ...' if rest else ''}"


def _operator_change(node: Node, replacement: str) -> tuple[Node, str] | None:
    """The token of the operator of a binary expression and what the mutant made of it, when the
    mutant is that same expression with another operator; ``None`` for any other change."""
    if node.type != "binary_expression":
        return None
    operator = node.child_by_field_name("operator")
    if operator is None:  # a binary expression always has one
        return None
    before, after = _side(node, "left"), _side(node, "right")
    if not replacement.startswith(before) or not replacement.endswith(after):
        return None
    changed = replacement[len(before) : len(replacement) - len(after)].strip()
    return (operator, changed) if changed else None


def _side(node: Node, field: str) -> str:
    side = node.child_by_field_name(field)
    text = None if side is None else side.text
    return "" if text is None else text.decode("utf-8")


def _site(
    mutant: ToolMutant,
    root: Node,
    source: str,
    lines: list[str],
    starts: list[int],
    arid: Arid | None,
    category_of: Callable[[str, Node, str], str | None],
) -> Site | None:
    """The mutant as a site of the method, or ``None`` when it is none: it is out of the text,
    of no family, or in an arid node."""
    if mutant.end_line > len(lines):
        return None
    start = _byte(lines, starts, mutant.line, mutant.column)
    end = _byte(lines, starts, mutant.end_line, mutant.end_column)
    if end <= start:
        return None
    node = root.descendant_for_byte_range(start, end)
    if node is None:
        return None
    original = source.encode("utf-8")[start:end].decode("utf-8", errors="replace")
    category = category_of(mutant.operator, node, original)
    if category is None:
        return None
    if arid is not None:
        change = _operator_change(node, mutant.replacement)
        if arid.spares(node) or (change is not None and arid.suppresses(*change)):
            return None
    removes = category in {"statement", "block"}
    return Site(
        line=mutant.line,
        start=start,
        end=end,
        original=original if removes else _one_line(original),
        mutant="" if removes else _one_line(mutant.replacement),
        category=category,
        function="",
    )


def _place(mutant: ToolMutant) -> tuple[int, int, int, int, str, str]:
    return (
        mutant.line,
        mutant.column,
        mutant.end_line,
        mutant.end_column,
        mutant.operator,
        mutant.replacement,
    )


def shown(
    mutants: Sequence[ToolMutant],
    source: str,
    path: str,
    seed: str,
    report_format: ReportFormat,
) -> list[tuple[Site, MutantStatus]]:
    """Of the ``mutants`` a tool ran in the file ``path``, whose text is ``source``, the ones
    that live and are shown: of a family of the method, in no arid node, one for a line and
    seven for the file, each with what the tool said of it.

    Raises ``ValueError`` for a file of a language without grammar and ``SyntaxError`` if the
    text does not parse, as ``forja.mutation.sites.discover``."""
    dialect, root = tree(source, path)
    rules = RULES.get(dialect.language)
    arid = Arid(rules) if rules is not None else None
    lines, starts = source.split("\n"), _offsets(source)
    category_of = CATEGORIES[report_format]
    status: dict[Site, MutantStatus] = {}
    # in an order of their own, whatever order the tool reported them in: two mutants of the same
    # piece of code are told apart by what each one makes of it, so the same line always shows
    # the same one
    for mutant in sorted(mutants, key=_place):
        if mutant.file != path or mutant.status not in ALIVE:
            continue
        site = _site(mutant, root, source, lines, starts, arid, category_of)
        if site is not None:
            status.setdefault(site, mutant.status)
    return [(site, status[site]) for site in choose(list(status), source, path, seed)]
