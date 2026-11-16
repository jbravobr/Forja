"""Arid nodes: the places where a change to the code says nothing about the tests.

The rule is the one of "State of Mutation Testing at Google" (Petrović and Ivanković, 2018,
section 4 and appendix A). A simple node is arid when a rule written by hand for its language
says so: a log line, a sleep, the reserve of memory. A compound node (an ``if``, a loop, a
``switch``) is arid when everything in its bodies is, and then neither the bodies nor the
condition are changed. No test worth keeping fails for a change there, so no mutant is made.

One walk of the tree serves every language; each language brings its rules (``Rules``). A language
with no rules here has no arid node.

The rules of Go are the general ones of the appendix, in the form Go gives them, and the ones the
appendix has for Go. One of the appendix is kept by the table of changes itself and needs no rule
here: ``<`` is never changed into ``!=`` (in the condition of a loop that is the same program).
The ones on what is never taken out for the compiler error it would leave (a ``return``, a
declaration, a label) are with the removal of statements, in ``forja.mutation.removal``.
"""

from typing import Protocol

from tree_sitter import Node


class Rules(Protocol):
    """What a language says of its own nodes."""

    def statement(self, node: Node) -> bool:
        """Whether the node is arid by a rule of the language, whatever is in it."""
        ...

    def expression(self, node: Node) -> bool:
        """Whether nothing in this expression is changed, though the statement that holds it is
        not arid: the statement still counts for the ``if`` or the loop around it."""
        ...

    def bodies(self, node: Node) -> list[Node] | None:
        """The statements of every body of a compound node; ``None`` for a node with no body."""
        ...

    def change(self, leaf: Node, mutant: str) -> bool:
        """Whether this one change of this token is left out, where the others of it are not."""
        ...

    def boundary(self, node: Node) -> bool:
        """Whether the node is code of its own (a function written inside an expression): what
        is around it says nothing of what is in it."""
        ...

    def removal(self, node: Node) -> bool:
        """Whether this statement is never taken out, though it is not arid: all it does is make
        a value nothing in which is changed either, for the reason that keeps it from change."""
        ...


class Arid:
    """Says of each token of one tree whether a change to it is suppressed, and of each statement
    or block whether it is left where it is."""

    def __init__(self, rules: Rules) -> None:
        self._rules = rules
        self._known: dict[tuple[int, int, str], bool] = {}

    def suppresses(self, leaf: Node, mutant: str) -> bool:
        """Whether changing ``leaf`` into ``mutant`` is left out: the change itself is, or a node
        around the token is arid."""
        return self._rules.change(leaf, mutant) or self._inside_arid(leaf)

    def keeps(self, node: Node) -> bool:
        """Whether the statement or the block ``node`` is not taken out: it is arid, a node
        around it is, or the language never takes it out."""
        return self._rules.removal(node) or self.arid(node) or self._inside_arid(node)

    def _inside_arid(self, node: Node) -> bool:
        """Whether a node around ``node`` is arid. The walk stops at a function written inside an
        expression: a function handed to a log line is not a log line, and its code is changed
        like any other."""
        around = node.parent
        while around is not None:
            if self._rules.boundary(around):
                return False
            if self._rules.expression(around) or self.arid(around):
                return True
            around = around.parent
        return False

    def arid(self, node: Node) -> bool:
        """The rule of the paper: what the language says of the node, or, of a compound node,
        every statement of its bodies arid. A compound node with nothing in it is arid."""
        key = (node.start_byte, node.end_byte, node.type)
        if key not in self._known:
            bodies = self._rules.bodies(node)
            self._known[key] = self._rules.statement(node) or (
                bodies is not None and all(self.arid(inside) for inside in bodies)
            )
        return self._known[key]


def _text(node: Node | None) -> str:
    text = None if node is None else node.text
    return "" if text is None else text.decode("utf-8")


def _child(node: Node | None, field: str) -> Node | None:
    return None if node is None else node.child_by_field_name(field)


def _named(node: Node | None, field: str) -> list[Node]:
    """The named children of the child of ``node`` called ``field``; none where it has no such
    child."""
    child = _child(node, field)
    return [] if child is None else child.named_children


# -- Go ------------------------------------------------------------------------------------------

GO_SWITCHES = frozenset(
    {"expression_switch_statement", "type_switch_statement", "select_statement"}
)
GO_CASES = frozenset({"expression_case", "type_case", "communication_case", "default_case"})
GO_CALLS_LATER = frozenset({"defer_statement", "go_statement"})
# what a log is written to: the package, or a variable or a field named after it
GO_LOGGERS = frozenset({"log", "logger", "slog", "klog", "glog"})
# and what writes a line of it, by how its name starts: ``Printf``, ``Infow``, ``Warningf``. A
# name is not enough: ``log`` may be the log of a ledger, whose ``Append`` is what the code is
# for. ``Fatal`` and ``Panic`` end the program and are no log line either.
GO_LOG_LINES = ("Print", "Debug", "Info", "Warn", "Error", "Trace")
GO_PRINTS = frozenset({"Print", "Printf", "Println"})  # of ``fmt``: the standard output
GO_BUILTIN_PRINTS = frozenset({"print", "println"})
GO_FLAGS = frozenset({"flag", "pflag"})  # the definition of a flag, with its default value
GO_TIMERS = frozenset({"After", "AfterFunc", "NewTicker", "NewTimer", "Tick"})  # of ``time``
GO_TIMEOUTS = frozenset({"WithDeadline", "WithTimeout"})  # of ``context``
GO_TIME_UNITS = frozenset(
    ("time", unit)
    for unit in ("Nanosecond", "Microsecond", "Millisecond", "Second", "Minute", "Hour")
)
# who makes an error out of a text: the text is not changed, and the error is still made or not
GO_ERROR_TEXTS = frozenset({("", "panic"), ("errors", "New"), ("fmt", "Errorf")})


def _go_statements(block: Node | None) -> list[Node]:
    """The statements of a block (or of a case), comments left out; none for no block."""
    holders = [] if block is None else block.named_children
    return [
        statement
        for holder in holders
        if holder.type == "statement_list"
        for statement in holder.named_children
        if statement.type != "comment"
    ]


def _go_callee(call: Node | None) -> tuple[str, str]:
    """Who is called, as ``(owner, name)``: ``("log", "Printf")`` for ``log.Printf`` and for
    ``s.log.Printf``, ``("", "make")`` for ``make``. The owner of a method of anything else is
    the text it is called on, which is the name of nothing. Empty names for what is no call."""
    function = _child(call, "function")
    if function is None:
        return "", ""
    if function.type == "identifier":
        return "", _text(function)
    operand = _child(function, "operand")
    # of ``s.log`` the owner is ``log``; what is not ``x.y`` has no field and is the owner itself
    field = _child(operand, "field")
    owner = operand if field is None else field
    return _text(owner), _text(_child(function, "field"))


def _go_arid_statement(owner: str, name: str) -> bool:
    """A call that is arid as a statement: nothing a unit test looks at depends on it. Only a
    call of a known owner: a method is not arid for its name alone, whatever the name is."""
    if owner.lower() in GO_LOGGERS:
        return name.startswith(GO_LOG_LINES)
    if owner == "fmt":
        return name in GO_PRINTS
    if owner == "":
        return name in GO_BUILTIN_PRINTS
    return owner in GO_FLAGS or (owner, name) in {("time", "Sleep"), ("runtime", "KeepAlive")}


def _go_tuning(owner: str, name: str) -> bool:
    """A call that says how much memory or how long, and not what is done: the reserve of
    ``make``, a timer, a timeout."""
    if owner == "time":
        return name in GO_TIMERS
    if owner == "context":
        return name in GO_TIMEOUTS
    return (owner, name) == ("", "make")


def _go_arid_expression(owner: str, name: str) -> bool:
    """A call whose arguments are not changed, in a statement that is not arid for that: the
    capacity of ``make``, the time of a timer or of a timeout, the text of an error."""
    return _go_tuning(owner, name) or (owner, name) in GO_ERROR_TEXTS


def _go_time_unit(node: Node) -> bool:
    """``time.Second`` and the like: the expression around it says how long, not what."""
    return (_text(_child(node, "operand")), _text(_child(node, "field"))) in GO_TIME_UNITS


def _go_values(node: Node) -> list[Node]:
    """What a statement makes, and does nothing else: the right side of an assignment, the call
    of a statement that is a call, what ``<-c`` receives from. None for any other statement."""
    if node.type == "assignment_statement":
        return _named(node, "right")
    if node.type != "expression_statement":
        return []
    return [
        _child(value, "operand") or value if value.type == "unary_expression" else value
        for value in node.named_children
    ]


def _go_tunes(value: Node) -> bool:
    """Whether a value is only an amount of memory or a length of time."""
    if value.type == "call_expression":
        return _go_tuning(*_go_callee(value))
    if value.type == "binary_expression":
        return any(_go_time_unit(side) for side in value.named_children)
    return _go_time_unit(value)


def _go_cache_lookup(node: Node) -> bool:
    """``if v, ok := cache[key]; ok { return v }``: the lookup of a cache. Without it the program
    computes the value again and answers the same, so no test tells the two apart."""
    start = _child(node, "initializer")
    names = [_text(name) for name in _named(start, "left")]
    looked_up = [value.type for value in _named(start, "right")]
    # two names, the second of them the whole condition, and one value read by an index
    if names[1:] != [_text(_child(node, "condition"))] or looked_up != ["index_expression"]:
        return False
    if _child(node, "alternative") is not None:
        return False
    body = _go_statements(_child(node, "consequence"))
    if [statement.type for statement in body] != ["return_statement"]:
        return False
    returned = {
        _text(value) for values in body[0].named_children for value in values.named_children
    }
    return names[0] in returned


def _go_length(node: Node | None) -> bool:
    return _go_callee(node) == ("", "len")


def _go_zero(node: Node | None) -> bool:
    return _text(node) == "0"


class GoRules:
    def statement(self, node: Node) -> bool:
        if node.type == "if_statement":
            return _go_cache_lookup(node)
        if node.type != "expression_statement" and node.type not in GO_CALLS_LATER:
            return False
        calls = [child for child in node.named_children if child.type == "call_expression"]
        return len(calls) == 1 and _go_arid_statement(*_go_callee(calls[0]))

    def expression(self, node: Node) -> bool:
        if node.type == "call_expression":
            owner, name = _go_callee(node)
            return _go_arid_statement(owner, name) or _go_arid_expression(owner, name)
        if node.type == "binary_expression":
            return any(_go_time_unit(side) for side in node.named_children)
        return False

    def bodies(self, node: Node) -> list[Node] | None:
        kind = node.type
        if kind == "if_statement":
            found = _go_statements(node.child_by_field_name("consequence"))
            # the ``else`` is one more statement: a block, or the ``if`` of an ``else if``
            other = node.child_by_field_name("alternative")
            return found if other is None else [*found, other]
        if kind == "for_statement":
            return _go_statements(node.child_by_field_name("body"))
        if kind in GO_SWITCHES:
            return [child for child in node.named_children if child.type in GO_CASES]
        if kind in GO_CASES or kind == "block":
            return _go_statements(node)
        return None

    def boundary(self, node: Node) -> bool:
        return node.type == "func_literal"

    def removal(self, node: Node) -> bool:
        """A statement that only reserves memory or only says how long is not taken out. The
        paper leaves both alone, the line deleted as much as the amount changed: without the
        reserve the program is slower and the same, and no unit test waits for a length of time.
        The text of an error is another matter: without the statement there is no error."""
        values = _go_values(node)
        return values != [] and all(_go_tunes(value) for value in values)

    def change(self, leaf: Node, mutant: str) -> bool:
        """The length of anything is never below zero: a comparison of ``len`` with ``0`` is not
        changed into one that is always true or never true, on either side of the operator."""
        # only a comparison has the two sides asked of here: a call of ``len`` and a ``0``
        left, right = _child(leaf.parent, "left"), _child(leaf.parent, "right")
        if _go_length(left) and _go_zero(right):
            return mutant in {"<", ">="}
        if _go_zero(left) and _go_length(right):
            return mutant in {">", "<="}
        return False


RULES: dict[str, Rules] = {"go": GoRules()}
