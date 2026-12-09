"""Statement block removal (SBR): the statements and the blocks a mutant takes out.

The fifth operator family of "State of Mutation Testing at Google" (Petrović and Ivanković, 2018,
figure 3: ``stmt -> ∅``), for the one language whose mutants the Forja makes, Go. What the paper
says of it, in appendix A, is what is done here:

- a statement is taken out whole, an ``if`` or a loop with all it holds;
- a block is not taken out: it is replaced by an empty one, so the code around it still compiles;
- a ``return`` is never taken out, and neither is a declaration (``var``, ``const``, ``type``,
  ``:=``) or a labelled statement: what is left would not compile.

The paper leaves those out for the compiler errors they cause, and names what is special in Go:
a variable or an import nobody reads is an error no flag turns off, so "deleting the only
statement using a variable in Go will result in a compilation error in the line declaring the
variable". A mutant that does not compile is killed by the build, whatever the tests are, and
takes the place of the one mutant its line gets. So what Go would refuse is not made either:

- taking out the only reading of a variable of the function, the only use of an import, or the
  only jump to a label;
- taking out the statement a function that returns a value has to end with.

Whether what is taken out is arid is not asked here (``forja.mutation.arid``).
"""

from bisect import bisect_left
from collections import Counter
from collections.abc import Callable, Iterator
from dataclasses import dataclass

from tree_sitter import Node


@dataclass(frozen=True, slots=True)
class Removal:
    node: Node
    category: str  # "statement" or "block"
    mutant: str  # what takes the place of the node
    inside: int = 0  # of a block, the line its first statement starts on


def _text(node: Node | None) -> str:
    text = None if node is None else node.text
    return "" if text is None else text.decode("utf-8")


def _walk(root: Node) -> Iterator[Node]:
    pending = [root]
    while pending:
        node = pending.pop()
        yield node
        pending.extend(reversed(node.named_children))


# -- Go ------------------------------------------------------------------------------------------

GO_FUNCTIONS = frozenset({"function_declaration", "method_declaration", "func_literal"})
GO_REMOVED = frozenset(
    {
        "expression_statement",
        "send_statement",
        "inc_statement",
        "dec_statement",
        "assignment_statement",
        "go_statement",
        "defer_statement",
        "if_statement",
        "for_statement",
        "expression_switch_statement",
        "type_switch_statement",
        "select_statement",
        "break_statement",
        "continue_statement",
        "fallthrough_statement",
    }
)
GO_SWITCHES = frozenset(
    {"expression_switch_statement", "type_switch_statement", "select_statement"}
)
GO_CASES = frozenset({"expression_case", "type_case", "communication_case", "default_case"})
# what opens a scope of names of its own, besides a function
GO_SCOPES = frozenset({"block", "if_statement", "for_statement"}) | GO_SWITCHES | GO_CASES
# a statement that stores what its right side gives: into new names with ``:=``, into what is
# there with ``=``
GO_STORES = frozenset(
    {"short_var_declaration", "assignment_statement", "range_clause", "receive_statement"}
)
GO_SPECS = frozenset({"var_spec", "const_spec"})
GO_PARAMETERS = frozenset({"parameter_declaration", "variadic_parameter_declaration"})
GO_HEADER = ("receiver", "parameters", "result")
GO_NAMES = frozenset({"identifier", "package_identifier"})
GO_NOT_READ = frozenset({"package_clause", "import_declaration", "comment"})
# where the last statement is the last thing the statement around it does
GO_ENDS_WITH_ITS_LAST = frozenset({"block", "if_statement", "labeled_statement"}) | (
    GO_SWITCHES | GO_CASES
)

_VISIT, _DECLARE, _HIDE, _ENTER, _LEAVE, _LEAVE_FUNCTION = range(6)
_Step = tuple[int, Node | None]


def _visits(nodes: list[Node]) -> list[_Step]:
    return [(_VISIT, node) for node in nodes]


def _fields(node: Node, *names: str) -> list[Node]:
    return [child for name in names for child in node.children_by_field_name(name)]


def _go_packages(spec: Node) -> list[str]:
    """The names an import may be used by, the likeliest first: the one it is given or, with
    none, the ones its path allows. The name is the one the package declares, which the path only
    suggests: the last part (``json`` of ``encoding/json``), without what a path has and a name
    cannot (``yaml`` of ``yaml.v3``, ``multierror`` of ``go-multierror``), or the part before it
    when the last is a version (``chi`` of ``chi/v5``, though ``v1`` of ``core/v1``). None for an
    import used by no name (``_`` and ``.``) and for ``C``, which Go does not ask to be used."""
    given = spec.child_by_field_name("name")
    if given is not None:
        return [_text(given)] if given.type == "package_identifier" else []
    path = _text(spec.child_by_field_name("path")).strip('"`')
    if path == "C":
        return []
    last = reversed(path.split("/")[-2:])
    return [part.split(".")[0].removeprefix("go-").removesuffix("-go") for part in last]


class GoReadings:
    """Where each name of a Go file is read, of the names Go wants read: a variable declared in
    a function, an import, a label. One walk of the file, in the order of its text, with the
    scopes of Go: a name is the one declared last in the scopes around the place it is read at.

    Types are not resolved, so the answer is by the name and can be wrong where a name is the key
    of a struct literal and a variable too. A wrong answer costs one mutant: one that does not
    compile is made, or one that would is not.
    """

    def __init__(self, root: Node) -> None:
        self._declared: list[int] = []  # where each name was declared, by its number
        self._read: list[tuple[int, int]] = []  # (where, the number of the name read there)
        self._scopes: list[dict[str, int | None]] = [{}]
        self._labels: list[dict[str, tuple[list[int], list[int]]]] = []
        self._steps: dict[str, Callable[[Node], list[_Step]]] = {
            **dict.fromkeys(GO_NOT_READ, self._nothing),
            **dict.fromkeys(GO_NAMES, self._name),
            **dict.fromkeys(GO_FUNCTIONS, self._function),
            **dict.fromkeys(GO_SCOPES, self._scope),
            **dict.fromkeys(GO_STORES, self._store),
            **dict.fromkeys(GO_SPECS, self._spec),
            **dict.fromkeys(GO_PARAMETERS, self._parameter),
            "label_name": self._label,
        }
        self._imports(root)
        self._run(root)
        self._read.sort()
        self._where = [where for where, _ in self._read]
        self._names = [name for _, name in self._read]
        self._times = Counter(self._names)

    def orphaned_by(self, node: Node) -> bool:
        """Whether, with ``node`` taken out, a name declared outside it is read nowhere: every
        reading of it is inside ``node``."""
        taken = range(node.start_byte, node.end_byte)
        low = bisect_left(self._where, taken.start)
        high = bisect_left(self._where, taken.stop)
        return any(
            times == self._times[name] and self._declared[name] not in taken
            for name, times in Counter(self._names[low:high]).items()
        )

    def _imports(self, root: Node) -> None:
        declarations = [top for top in root.named_children if top.type == "import_declaration"]
        found = (node for declaration in declarations for node in _walk(declaration))
        specs = [node for node in found if node.type == "import_spec"]
        named = [(_go_packages(spec), self._new(spec.start_byte)) for spec in specs]
        # the likeliest name of every import before the other name of any: ``unicode`` is the
        # import of that path, and the one of ``unicode/utf8`` only where no import has it
        for place in (0, 1):
            for names, number in named:
                for name in names[place : place + 1]:
                    self._scopes[0].setdefault(name, number)

    def _new(self, where: int) -> int:
        self._declared.append(where)
        return len(self._declared) - 1

    def _run(self, root: Node) -> None:
        pending: list[_Step] = [(_VISIT, root)]
        while pending:
            step, node = pending.pop()
            if step == _ENTER:
                self._scopes.append({})
            elif step == _LEAVE:
                self._scopes.pop()
            elif step == _LEAVE_FUNCTION:
                self._scopes.pop()
                self._close_labels()
            elif node is not None:
                pending.extend(reversed(self._done(step, node)))

    def _done(self, step: int, node: Node) -> list[_Step]:
        if step == _VISIT:
            return self._steps.get(node.type, self._children)(node)
        names = [node] if node.type == "identifier" else node.named_children
        for name in names:
            self._bind(name, declared=step == _DECLARE)
        return []

    def _bind(self, name: Node, declared: bool) -> None:
        """A name of the scope from here on. One the scope already has is the same variable:
        ``x, err := f()`` stores into the ``err`` that is there."""
        text, scope = _text(name), self._scopes[-1]
        if name.type == "identifier" and text != "_" and text not in scope:
            scope[text] = self._new(name.start_byte) if declared else None

    def _nothing(self, node: Node) -> list[_Step]:
        return []

    def _children(self, node: Node) -> list[_Step]:
        return _visits(node.named_children)

    def _name(self, node: Node) -> list[_Step]:
        text = _text(node)
        for scope in reversed(self._scopes):
            if text in scope:
                found = scope[text]
                if found is not None:
                    self._read.append((node.start_byte, found))
                break
        return []

    def _scope(self, node: Node) -> list[_Step]:
        """The name a type switch gives its value (``switch v := v.(type)``) is of the cases: the
        value is read before it, and may be the name outside."""
        alias = node.child_by_field_name("alias")
        head = [c for c in node.named_children if c.type not in GO_CASES and c != alias]
        cases = [c for c in node.named_children if c.type in GO_CASES]
        named = [] if alias is None else [(_DECLARE, alias)]
        return [(_ENTER, None), *_visits(head), *named, *_visits(cases), (_LEAVE, None)]

    def _function(self, node: Node) -> list[_Step]:
        """The parameters and the results are names of the scope of the body, and Go does not ask
        that they be read."""
        self._labels.append({})
        header = _fields(node, *GO_HEADER)
        hidden = [
            (_HIDE, name)
            for part in header
            for parameter in part.named_children
            if parameter.type in GO_PARAMETERS
            for name in parameter.children_by_field_name("name")
        ]
        body = node.child_by_field_name("body")
        inside = [] if body is None else body.named_children
        return [
            (_ENTER, None),
            *hidden,
            *_visits(header),
            *_visits(inside),
            (_LEAVE_FUNCTION, None),
        ]

    def _parameter(self, node: Node) -> list[_Step]:
        return _visits(_fields(node, "type"))  # the name is of the function, bound when it opens

    def _store(self, node: Node) -> list[_Step]:
        """The right side is read first: in ``x := x + 1`` the ``x`` read is the one outside. A
        name alone on the left of ``=`` is written, not read; anything else there is read (the
        ``p`` of ``p.x = 1``, the whole left of ``x += 1``)."""
        operator = next((child.type for child in node.children if not child.is_named), "")
        left, right = node.child_by_field_name("left"), _fields(node, "right")
        if left is None:
            return _visits(right)
        if operator == ":=":
            return [*_visits(right), (_DECLARE, left)]
        if operator == "=":
            return _visits(
                right + [side for side in left.named_children if side.type != "identifier"]
            )
        return _visits([*right, left])

    def _spec(self, node: Node) -> list[_Step]:
        """``var`` in a function declares names Go wants read. ``const``, and ``var`` outside
        every function, only hide the names around them."""
        step = _DECLARE if node.type == "var_spec" and self._labels else _HIDE
        names = node.children_by_field_name("name")
        return [*_visits(_fields(node, "type", "value")), *((step, name) for name in names)]

    def _label(self, node: Node) -> list[_Step]:
        defines = node.parent is not None and node.parent.type == "labeled_statement"
        defined, jumps = self._labels[-1].setdefault(_text(node), ([], []))
        (defined if defines else jumps).append(node.start_byte)
        return []

    def _close_labels(self) -> None:
        """A label is of its function, and a jump may come before it: they meet when it ends."""
        for defined, jumps in self._labels.pop().values():
            if len(defined) == 1:
                label = self._new(defined[0])
                self._read.extend((jump, label) for jump in jumps)


def _go_last(statement: Node) -> bool:
    """Whether no statement comes after this one in its list: a comment is none."""
    following = statement.next_named_sibling
    while following is not None and following.type == "comment":
        following = following.next_named_sibling
    return following is None


def _go_ends_function(node: Node) -> bool:
    """Whether ``node`` is what a function that returns a value has to end with: its last
    statement or, down the branches of that one, the last of each. Without it Go says "missing
    return". The body of a loop is never that: the loop ends the function, whatever is in it."""
    current, parent = node, node.parent
    while parent is not None and parent.type not in GO_FUNCTIONS:
        if parent.type == "statement_list":
            if not _go_last(current):
                return False
        elif parent.type not in GO_ENDS_WITH_ITS_LAST:
            return False
        current, parent = parent, parent.parent
    return parent is not None and parent.child_by_field_name("result") is not None


def _go_first(block: Node) -> Node | None:
    """The first statement of a block; ``None`` for a block with none."""
    inside = [
        statement
        for holder in block.named_children
        if holder.type == "statement_list"
        for statement in holder.named_children
        if statement.type != "comment"
    ]
    return inside[0] if inside else None


def _go_candidates(root: Node) -> Iterator[Removal]:
    """Every statement Go lets be taken out by its kind, and every block that can be emptied: the
    one of an ``if``, of an ``else``, of a loop, and the one that is a statement. The body of a
    function is of its declaration, and is left."""
    for node in _walk(root):
        parent = node.parent
        if parent is None:
            continue
        listed = parent.type == "statement_list"
        if listed and node.type in GO_REMOVED:
            yield Removal(node, "statement", "")
        elif node.type == "block" and (listed or parent.type in {"if_statement", "for_statement"}):
            first = _go_first(node)
            if first is not None:
                yield Removal(node, "block", "{}", first.start_point[0] + 1)


def go_removals(root: Node) -> list[Removal]:
    """What can be taken out of a Go file and leave one that compiles."""
    readings = GoReadings(root)
    return [
        removal
        for removal in _go_candidates(root)
        if not _go_ends_function(removal.node) and not readings.orphaned_by(removal.node)
    ]


REMOVALS: dict[str, Callable[[Node], list[Removal]]] = {"go": go_removals}
