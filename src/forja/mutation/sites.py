"""Find the mutation sites of a Go source file: the places the engine of the Forja can change.

Go is the one language whose mutants the Forja makes; in every other one a tool of the language
does (``forja.mutation.tool``). An operator changes only inside a binary expression; ``!`` and a
unary ``-`` are deleted; ``true`` and ``false`` swap; of the numbers only ``0`` and ``1`` swap.
``*`` changes into ``/`` and ``/`` does not change. Strings and comments hold no site, and
neither does code outside a function.

The tree of a file is read here for every language that has a grammar (``tree``): the mutants a
tool reports are placed in it.
"""

from collections.abc import Iterator
from functools import cache

from tree_sitter import Language, Node, Parser

from forja.checks.structure import Dialect, dialect_of
from forja.mutation.arid import RULES, Arid
from forja.mutation.model import Site
from forja.mutation.removal import REMOVALS

LANGUAGE = "go"
BINARY = {
    "+": "-",
    "-": "+",
    "*": "/",
    ">": ">=",
    ">=": ">",
    "<": "<=",
    "<=": "<",
    "==": "!=",
    "!=": "==",
    "&&": "||",
    "||": "&&",
}
BOOLEANS = {"true": "false", "false": "true"}
FUNCTIONS = frozenset({"function_declaration", "method_declaration"})


def _category(token: str) -> str:
    if token in {"+", "-", "*"}:
        return "arithmetic"
    if token in {">", ">=", "<", "<="}:
        return "comparison"
    if token in {"==", "!="}:
        return "equality"
    return "logical"


def _text(node: Node) -> str:
    return node.text.decode("utf-8") if node.text is not None else ""


def _change(node: Node) -> tuple[str, str, str] | None:
    """The one change a leaf allows as ``(original, mutant, category)``, if any."""
    token = _text(node)
    parent = node.parent.type if node.parent is not None else ""
    if parent == "binary_expression" and token in BINARY:
        return token, BINARY[token], _category(token)
    if token in {"!", "-"} and parent == "unary_expression":
        return token, "", "unary"
    if node.type in BOOLEANS:
        return token, BOOLEANS[token], "boolean"
    if node.type == "int_literal" and token in {"0", "1"}:
        return token, "1" if token == "0" else "0", "constant"
    return None


def _statement_line(node: Node) -> int:
    """The line the statement or declaration around ``node`` starts on; its own line if none."""
    current = node.parent
    while current is not None:
        if current.type.endswith(("_statement", "_declaration")):
            return current.start_point[0] + 1
        current = current.parent
    return node.start_point[0] + 1


def _leaves(root: Node) -> Iterator[Node]:
    pending = [root]
    while pending:
        node = pending.pop()
        if node.child_count == 0:
            yield node
        else:
            pending.extend(reversed(node.children))


def _owner(node: Node) -> str | None:
    """The name of the function or method that holds ``node``, or ``None`` outside of one."""
    current = node.parent
    while current is not None:
        if current.type in FUNCTIONS:
            name = current.child_by_field_name("name")
            return _text(name) if name is not None else "<anonymous>"
        current = current.parent
    return None


@cache
def _parser(dialect: Dialect) -> Parser:
    parser = Parser()
    parser.language = Language(dialect.grammar())
    return parser


def tree(source: str, path: str) -> tuple[Dialect, Node]:
    """The dialect of ``path`` and the root of the tree of ``source`` in it. Raises ``ValueError``
    for a file of a language without grammar and ``SyntaxError`` if the text does not parse."""
    dialect = dialect_of(path)
    if dialect is None:
        raise ValueError(f"no grammar for {path}")
    parsed = _parser(dialect).parse(source.encode("utf-8"))
    if parsed.root_node.has_error:
        raise SyntaxError(f"{path} does not parse")
    return dialect, parsed.root_node


def _found(source: str, path: str, productive_only: bool) -> list[Site]:
    dialect, root = tree(source, path)
    if dialect.language != LANGUAGE:
        raise ValueError(f"no mutation rules for {path}: a tool makes the mutants of its language")
    arid = Arid(RULES[LANGUAGE]) if productive_only else None
    found: list[Site] = []
    for leaf in _leaves(root):
        change = _change(leaf)
        owner = _owner(leaf) if change is not None else None
        if change is None or owner is None:
            continue
        original, mutant, category = change
        if arid is not None and arid.suppresses(leaf, mutant):
            continue
        found.append(
            Site(
                line=leaf.start_point[0] + 1,
                start=leaf.start_byte,
                end=leaf.end_byte,
                original=original,
                mutant=mutant,
                category=category,
                function=owner,
                anchor_line=_statement_line(leaf),
            )
        )
    if arid is not None:
        found += _removed(root, arid)
    return sorted(found, key=lambda site: (site.line, site.start, site.end))


def _removed(root: Node, arid: Arid) -> list[Site]:
    """The statements and the blocks of a function that can be taken out
    (``forja.mutation.removal``), and that are not arid."""
    found: list[Site] = []
    for removal in REMOVALS[LANGUAGE](root):
        node = removal.node
        owner = _owner(node)
        if owner is None or arid.keeps(node):
            continue
        found.append(
            Site(
                line=node.start_point[0] + 1,
                start=node.start_byte,
                end=node.end_byte,
                original=_text(node),
                mutant=removal.mutant,
                category=removal.category,
                function=owner,
                inside=removal.inside,
            )
        )
    return found


def discover(source: str, path: str) -> list[Site]:
    """The places of the Go file ``path``, whose text is ``source``, where an operator, a boolean
    or a number can change, in file order and in arid code too.

    Raises ``ValueError`` for a file that is not Go and ``SyntaxError`` if the text does not
    parse.
    """
    return _found(source, path, productive_only=False)


def productive(source: str, path: str) -> list[Site]:
    """The sites of Google's method: the ones of ``discover`` outside the arid nodes of
    ``source`` (``forja.mutation.arid``), which a test worth keeping could notice, and with them
    the statements and the blocks that can be taken out (``forja.mutation.removal``). Same errors
    as ``discover``."""
    return _found(source, path, productive_only=True)
