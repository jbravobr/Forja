"""The mutants a tool of the language made and ran by itself, judged by the method.

Where a tool runs the mutants (StrykerJS, Stryker.NET, PIT), it is told the lines of the attempt
and runs every mutant it can make that lies whole inside them, or, where it cannot be told lines
(PIT), every mutant of the classes they are in. What is the Forja's is the same in every language,
and is applied here to what the tool reports: a mutant of no operator family of the method is not
looked at, a mutant in an arid node is no finding (``forja.mutation.arid``), and of the mutants
that live one is shown for a line and seven for a file (``forja.mutation.choice``), drawn as they
are where the Forja makes the mutants itself.

A mutant lives when every test that ran passed, and also when the tool found no test that reaches
it: the line is one a test runs, or the attempt would have been turned back for a line with no
test, so the code is reached by the tests and the change is seen by none.

The tool also says which lines have code a test should run, in a file the coverage report never
saw (no test loads it): the ones it can make a mutant on (``makeable``, for a tool that lists its
mutants before any runs) or the ones it made a mutant on that no test killed (``unreached``).
"""

import ast
import re
from collections.abc import Callable, Iterable, Sequence

from tree_sitter import Node

from forja.core.reports.formats import ReportFormat
from forja.core.reports.models import MutantStatus, ToolMutant
from forja.mutation.arid import RULES, Arid
from forja.mutation.choice import choose, one_for_each_place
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

# Stryker.NET writes the same report and names in it the change, not the mutator. The names it
# gives the changes of the operator families of the method, by the category each one belongs to.
# The ones that are not here are of no family (the text of a string, a method of a string, of
# LINQ or of ``Math`` swapped for another, what a collection starts with, a regular expression,
# ``checked``): the tool is told not to make them, and one that shows up is not looked at.
STRYKER_NET = {
    "Arithmetic mutation": "arithmetic",
    "Bitwise mutation": "arithmetic",  # ``&`` for ``|``, a shift for the other: as with PIT
    "Equality mutation": "comparison",
    "Conditional (true) mutation": "comparison",  # the condition of ``x ? a : b``
    "Conditional (false) mutation": "comparison",
    "Logical mutation": "logical",
    "Null coalescing mutation (left to right)": "logical",  # ``a ?? b``, a connector as ``||``
    "Null coalescing mutation (remove left)": "logical",
    "Null coalescing mutation (remove right)": "logical",
    "Boolean mutation": "boolean",
    "Negate expression": "boolean",  # the condition of an ``if`` or of a ``while``, denied
    "Statement mutation": "statement",
    "Block removal mutation": "block",
}
# The changes of one operator into another are named by the two kinds of node the compiler gives
# them: ``AddAssignmentExpression to SubtractAssignmentExpression mutation``,
# ``LogicalNotExpression to un-LogicalNotExpression mutation``.
_NET_KINDS = re.compile(r"^(\w+)Expression to (?:un-)?\w+Expression mutation$")
_NET_UNARY = frozenset(
    {
        "UnaryMinus",
        "UnaryPlus",
        "BitwiseNot",
        "PreIncrement",
        "PreDecrement",
        "PostIncrement",
        "PostDecrement",
    }
)


def _stryker_net(operator: str) -> str | None:
    named = STRYKER_NET.get(operator)
    kinds = _NET_KINDS.match(operator)
    if named is not None or kinds is None:
        return named
    kind = kinds.group(1)
    if kind.endswith("Assignment"):
        return "logical" if kind == "CoalesceAssignment" else "arithmetic"  # ``??=`` made ``=``
    if kind == "LogicalNot":
        return "boolean"
    return "unary" if kind in _NET_UNARY else None


def _stryker(operator: str, node: Node, original: str) -> str | None:
    if operator == "AssignmentOperator" and any(sign in original for sign in _LOGICAL_ASSIGNMENTS):
        return "logical"
    if operator == "ConditionalExpression" and node.type in _CASES:
        return "block"  # the statements of a ``case`` taken out
    return STRYKER.get(operator) or _stryker_net(operator)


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


# -- PIT -----------------------------------------------------------------------------------------
#
# PIT changes the compiled class and says the line of each mutant, never the column. What it
# changed is looked for in the source: the nodes of the line that the mutator works on. One such
# node, and the change is written as the code would read; more than one, and the statement of the
# line is shown with the sentence PIT describes the change with, because nothing says which of
# them it was. A mutant is in arid code when every node it may be in is.

# The mutators of PIT, by the category of ``forja.mutation.model.FAMILIES`` each one belongs to.
# The four that take a condition out are named by what they start with. PIT has none for a
# logical connector: in the compiled class ``&&`` and ``||`` are jumps, one for each condition.
PIT = {
    "MathMutator": "arithmetic",
    "ConditionalsBoundaryMutator": "comparison",
    "NegateConditionalsMutator": "comparison",
    "RemoveConditionalMutator": "comparison",
    "IncrementsMutator": "unary",
    "InvertNegsMutator": "unary",
    "BooleanTrueReturnValsMutator": "boolean",
    "BooleanFalseReturnValsMutator": "boolean",
    # what a method returns made zero, empty or null: of no family of the method, and on by
    # decision of the owner, as every mutator PIT turns on by itself. They count with the family
    # of the booleans a method returns
    "PrimitiveReturnsMutator": "constant",
    "EmptyObjectReturnValsMutator": "constant",
    "NullReturnValsMutator": "constant",
    "VoidMethodCallMutator": "statement",
    "NonVoidMethodCallMutator": "statement",
}
_PIT_MATH = {
    "+": "-",
    "-": "+",
    "*": "/",
    "/": "*",
    "%": "*",
    "&": "|",
    "|": "&",
    "^": "&",
    "<<": ">>",
    ">>": "<<",
    ">>>": "<<",
}
_PIT_BOUNDARY = {"<": "<=", "<=": "<", ">": ">=", ">=": ">"}
_PIT_NEGATED = {"==": "!=", "!=": "==", "<=": ">", ">=": "<", "<": ">=", ">": "<="}
_PIT_CALL = "removed call to "
_JAVA_STATEMENTS = ("_statement", "_declaration")


def _pit_name(operator: str) -> str:
    """The mutator without what tells its variants apart (``RemoveConditionalMutator_ORDER_IF``)."""
    return operator.partition("_")[0]


def _sign(node: Node) -> str:
    """The operator of a binary expression or of an assignment; empty for any other node."""
    operator = node.child_by_field_name("operator")
    text = None if operator is None else operator.text
    return "" if text is None else text.decode("utf-8")


def _pit_called(description: str) -> str:
    """The name of the method a mutant took the call of out (``java/util/List::add``)."""
    return description.removeprefix(_PIT_CALL).rpartition("::")[2]


def _math_place(node: Node, _description: str) -> bool:
    """A sum, a product, a shift, a bitwise operation; the same with an assignment (``a += b``);
    and ``x++`` on a field, which the compiler writes as a sum."""
    if node.type == "update_expression":
        return True
    signs = _PIT_MATH if node.type == "binary_expression" else {f"{s}=" for s in _PIT_MATH}
    return _sign(node) in signs


def _negation_place(node: Node, _description: str) -> bool:
    text = node.text or b""
    return node.type == "unary_expression" and text.startswith(b"-")


def _call_place(node: Node, description: str) -> bool:
    """Only the call that is a statement of its own is a statement taken out. The call inside an
    expression is a value put in its place, which is of no family of the method."""
    call = node.named_children[0] if node.type == "expression_statement" else None
    called = None if call is None else call.child_by_field_name("name")
    return called is not None and called.text == _pit_called(description).encode("utf-8")


# What says whether a node is code a mutator works on, by the mutator. Only a comparison has one
# of the signs of the two tables of comparisons. The mutators that change what a method returns
# are not here: what they change has no node of its own, and the statement of the line stands
# for it.
_PIT_PLACES: dict[str, Callable[[Node, str], bool]] = {
    "MathMutator": _math_place,
    "ConditionalsBoundaryMutator": lambda node, _: _sign(node) in _PIT_BOUNDARY,
    "NegateConditionalsMutator": lambda node, _: _sign(node) in _PIT_NEGATED,
    "RemoveConditionalMutator": lambda node, _: _sign(node) in _PIT_NEGATED,
    "IncrementsMutator": lambda node, _: (
        node.type == "update_expression" or _sign(node) in {"+=", "-="}
    ),
    "InvertNegsMutator": _negation_place,
    "VoidMethodCallMutator": _call_place,
    "NonVoidMethodCallMutator": _call_place,
}


def _on_line(root: Node, line: int) -> list[Node]:
    """Every named node that has a part on ``line`` (from one), the ones outside first."""
    found: list[Node] = []
    pending = [root]
    while pending:
        node = pending.pop()
        if node.start_point[0] + 1 > line or node.end_point[0] + 1 < line:
            continue
        if node.is_named:
            found.append(node)
        pending.extend(reversed(node.children))
    return found


def _pit_change(name: str, node: Node, description: str) -> tuple[str, str]:
    """What the mutant made of ``node``, as ``(original, mutant)``: the code as it would read,
    for the changes that have one way to be read, and the sentence of PIT for the others."""
    original = _one_line((node.text or b"").decode("utf-8"))
    sign = _sign(node)
    table = {
        "MathMutator": _PIT_MATH,
        "ConditionalsBoundaryMutator": _PIT_BOUNDARY,
        "NegateConditionalsMutator": _PIT_NEGATED,
    }.get(name)
    if table is not None and node.type == "binary_expression" and sign in table:
        return original, f"{_side(node, 'left')} {table[sign]} {_side(node, 'right')}"
    if name == "RemoveConditionalMutator":
        return original, description.rpartition(" ")[2]  # ``... with true`` or ``... with false``
    return original, description.partition(" for ")[0]


def _pit_site(mutant: ToolMutant, root: Node, arid: Arid | None) -> Site | None:
    """The mutant of PIT as a site of the method, or ``None`` when it is none: of a mutator of no
    family, in no code the mutator works on, or in arid code."""
    name = _pit_name(mutant.operator)
    category = PIT.get(name)
    if category is None:
        return None
    description = mutant.replacement
    fits = _PIT_PLACES.get(name)
    on_line = _on_line(root, mutant.line)
    nodes = [] if fits is None else [node for node in on_line if fits(node, description)]
    statement = _pit_statement(on_line, mutant.line)
    if not nodes and category != "statement" and statement is not None:
        # a condition with no comparison in it (``if (ready)``), what a method returns: the
        # statement of the line stands for it
        nodes = [statement]
    if arid is not None:
        nodes = [node for node in nodes if not _pit_spared(name, node, arid)]
    if not nodes:
        return None
    if len(nodes) > 1 and statement is not None:  # nothing says which of them it was
        node = statement
        original = _one_line((node.text or b"").decode("utf-8"))
        changed = description
    else:
        node = nodes[0]
        original, changed = _pit_change(name, node, description)
    removes = category == "statement"
    return Site(
        line=mutant.line,
        start=node.start_byte,
        end=node.end_byte,
        original=(node.text or b"").decode("utf-8") if removes else original,
        mutant="" if removes else changed,
        category=category,
        function="",
    )


def _pit_spared(name: str, node: Node, arid: Arid) -> bool:
    """Whether the change the mutator ``name`` makes to ``node`` is left out."""
    if arid.spares(node):
        return True
    operator = node.child_by_field_name("operator")
    if name != "ConditionalsBoundaryMutator" or operator is None:
        return False
    changed = _PIT_BOUNDARY.get(_sign(node))
    return changed is not None and arid.suppresses(operator, changed)


def _pit_statement(on_line: list[Node], line: int) -> Node | None:
    """The statement or declaration of ``line``, of the nodes that have a part on it (the ones
    outside first): the outermost that starts on it or, when none does, the innermost."""
    found = [node for node in on_line if node.type.endswith(_JAVA_STATEMENTS)]
    starting = [node for node in found if node.start_point.row + 1 == line]
    return next(iter(starting or reversed(found)), None)


# -- cosmic-ray ----------------------------------------------------------------------------------
#
# cosmic-ray says where each mutant is and names the operator that makes it; the name says the
# change (``core/ReplaceBinaryOperator_Add_Sub``). It makes every change of one operator into
# another, and the Forja, which tells it which mutants to run, takes the ones of the families of
# the method. A change that breaks the types of the operands, or that may never end, would be
# killed by any test that runs the line, and would say the line is tested when it is only run:
# an arithmetic operator is changed into another arithmetic one and never into ``**``, a bitwise
# one into another bitwise one, a shift into the other shift, a comparison into another
# comparison, and ``is`` into ``is not``. The tables were taken from the source of cosmic-ray
# 8.9.0, operator by operator.

_COSMIC_RAY_ARITHMETIC = {
    "Add": "+",
    "Sub": "-",
    "Mul": "*",
    "Div": "/",
    "FloorDiv": "//",
    "Mod": "%",
}
_COSMIC_RAY_BITWISE = {"BitOr": "|", "BitAnd": "&", "BitXor": "^"}
_COSMIC_RAY_SHIFTS = {"LShift": "<<", "RShift": ">>"}
_COSMIC_RAY_COMPARISONS = {
    "Eq": "==",
    "NotEq": "!=",
    "Lt": "<",
    "LtE": "<=",
    "Gt": ">",
    "GtE": ">=",
}
_COSMIC_RAY_IDENTITY = {"Is": "is", "IsNot": "is not"}
_COSMIC_RAY_UNARY = {"UAdd": "+", "USub": "-", "Invert": "~", "Not": "not"}
# the operators with one change each: the category and what is written
_COSMIC_RAY_WORDS = {
    "ReplaceTrueWithFalse": ("boolean", "False"),
    "ReplaceFalseWithTrue": ("boolean", "True"),
    "ReplaceAndWithOr": ("logical", "or"),
    "ReplaceOrWithAnd": ("logical", "and"),
    # the loop that never runs its body: the block of the ``for`` taken out
    "ZeroIterationForLoop": ("block", "[]"),
}


def _cosmic_ray_swap(
    rest: str, category: str, *groups: dict[str, str], also_from: str | None = None
) -> tuple[str, str] | None:
    """The change ``<from>_<to>`` of one operator into another of the same group, or of
    ``also_from`` into one of a group."""
    before, _, after = rest.partition("_")
    for group in groups:
        if after in group and (before in group or before == also_from):
            return category, group[after]
    return None


def _cosmic_ray_number(original: str, offset: str) -> str:
    """The number cosmic-ray writes in place of ``original``: one more, or one less."""
    try:
        value = ast.literal_eval(original)
        return str(value + (1 if offset == "+1" else -1))
    except (ValueError, SyntaxError, TypeError, MemoryError, RecursionError):
        return f"{original} {offset[:1]} 1"  # what it makes of it, when the text is no number


def cosmic_ray_change(operator: str, original: str, offset: str) -> tuple[str, str] | None:
    """What the mutant of the cosmic-ray operator ``operator`` makes of the code ``original``, as
    ``(category, text)`` with the category of ``forja.mutation.model.FAMILIES`` it belongs to;
    ``None`` for the mutants the Forja does not have run. ``offset`` is what the report says of
    a number that is replaced: ``+1`` or ``-1``.

    Of no family, and so not run: ``break`` made ``continue`` and back, the class of an
    exception in an ``except``, a decorator taken out, and the operators that need a variable
    named in the configuration."""
    kind, _, rest = operator.removeprefix("core/").partition("_")
    if kind == "ReplaceBinaryOperator":
        return _cosmic_ray_swap(
            rest, "arithmetic", _COSMIC_RAY_ARITHMETIC, also_from="Pow"
        ) or _cosmic_ray_swap(rest, "arithmetic", _COSMIC_RAY_BITWISE, _COSMIC_RAY_SHIFTS)
    if kind == "ReplaceComparisonOperator":
        return _cosmic_ray_swap(rest, "comparison", _COSMIC_RAY_COMPARISONS, _COSMIC_RAY_IDENTITY)
    if kind == "ReplaceUnaryOperator":
        if rest.startswith("Delete_"):
            return "unary", ""
        after = rest.partition("_")[2]
        return ("unary", _COSMIC_RAY_UNARY[after]) if after in _COSMIC_RAY_UNARY else None
    if kind == "AddNot":  # the condition of an ``if``, of a ``while`` or of ``a if b else c``
        return "boolean", f"not {original.strip()}"
    if kind == "NumberReplacer":
        return "constant", _cosmic_ray_number(original, offset)
    return _COSMIC_RAY_WORDS.get(kind)


def _cosmic_ray_site(
    mutant: ToolMutant,
    root: Node,
    source: str,
    lines: list[str],
    starts: list[int],
    arid: Arid | None,
) -> Site | None:
    """The mutant cosmic-ray can make as a site of the method, or ``None`` when it is none: it is
    out of the text, of no family, or in an arid node."""
    if mutant.end_line > len(lines):
        return None
    start = _byte(lines, starts, mutant.line, mutant.column)
    end = _byte(lines, starts, mutant.end_line, mutant.end_column)
    node = root.descendant_for_byte_range(start, end) if end > start else None
    if node is None:
        return None
    original = source.encode("utf-8")[start:end].decode("utf-8", errors="replace")
    change = cosmic_ray_change(mutant.operator, original, mutant.replacement)
    if change is None:
        return None
    category, written = change
    if arid is not None and (arid.spares(node) or arid.suppresses(node, written)):
        return None
    return Site(
        line=mutant.line,
        start=start,
        end=end,
        original=_one_line(original),
        mutant=_one_line(written),
        category=category,
        function="",
    )


def chosen(
    mutants: Sequence[ToolMutant], source: str, path: str, seed: str
) -> list[tuple[Site, str]]:
    """Of the ``mutants`` a tool can make in the file ``path``, whose text is ``source``, and
    waits to be told to run, the ones it is told to: of a family of the method, in no arid node,
    one for a line and seven for the file, drawn as they are where the Forja makes the mutants
    itself. Each one comes with the name the tool runs it by.

    Raises ``ValueError`` for a file of a language without grammar and ``SyntaxError`` if the
    text does not parse, as ``forja.mutation.sites.discover``."""
    dialect, root = tree(source, path)
    rules = RULES.get(dialect.language)
    arid = Arid(rules) if rules is not None else None
    lines, starts = source.split("\n"), _offsets(source)
    names: dict[Site, str] = {}
    for mutant in sorted(mutants, key=_place):
        if mutant.file != path or mutant.status is not MutantStatus.PENDING or not mutant.id:
            continue
        site = _cosmic_ray_site(mutant, root, source, lines, starts, arid)
        if site is not None:
            names.setdefault(site, mutant.id)
    candidates = one_for_each_place(list(names), source, path, seed)
    return [(site, names[site]) for site in choose(candidates, source, path, seed)]


def makeable(mutants: Sequence[ToolMutant], source: str, path: str) -> frozenset[int]:
    """The lines of the file ``path``, whose text is ``source``, that a tool that lists its
    ``mutants`` can make one on, of a family of the method, in arid code or not: the lines that
    have code a test should run, in a file the coverage report never saw.

    Same errors as ``chosen``."""
    _, root = tree(source, path)
    lines, starts = source.split("\n"), _offsets(source)
    found = set()
    for mutant in mutants:
        if mutant.file != path or mutant.status is not MutantStatus.PENDING:
            continue
        site = _cosmic_ray_site(mutant, root, source, lines, starts, None)
        if site is not None:
            found.add(site.line)
    return frozenset(found)


def unreached(
    mutants: Sequence[ToolMutant], source: str, path: str, report_format: ReportFormat
) -> frozenset[int]:
    """The lines of the file ``path``, whose text is ``source``, on which a tool that ran its
    ``mutants`` made one of a family of the method that no test killed, in arid code or not. In
    a file the coverage report never saw, they are lines no test runs, whether the tool says the
    mutant was reached by no test or that it survived (as StrykerJS says, in a real run, of a
    mutant in a file no test imports).

    Same errors as ``shown``."""
    _, root = tree(source, path)
    lines, starts = source.split("\n"), _offsets(source)
    found = set()
    for mutant in mutants:
        if mutant.file != path or mutant.status not in ALIVE:
            continue
        site = _ran_site(mutant, root, source, lines, starts, None, report_format)
        if site is not None:
            found.add(site.line)
    return frozenset(found)


def _ran_site(
    mutant: ToolMutant,
    root: Node,
    source: str,
    lines: list[str],
    starts: list[int],
    arid: Arid | None,
    report_format: ReportFormat,
) -> Site | None:
    """The mutant a tool made and ran as a site of the method, by the format its report came in;
    ``None`` when it is none."""
    category_of = CATEGORIES.get(report_format)
    if category_of is None:  # PIT: a line and no column
        return _pit_site(mutant, root, arid)
    return _site(mutant, root, source, lines, starts, arid, category_of)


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
    status: dict[Site, MutantStatus] = {}
    # in an order of their own, whatever order the tool reported them in: two mutants of the same
    # piece of code are told apart by what each one makes of it, so the same line always shows
    # the same one
    for mutant in sorted(mutants, key=_place):
        if mutant.file != path or mutant.status not in ALIVE:
            continue
        site = _ran_site(mutant, root, source, lines, starts, arid, report_format)
        if site is not None:
            status.setdefault(site, mutant.status)
    return [(site, status[site]) for site in choose(list(status), source, path, seed)]
