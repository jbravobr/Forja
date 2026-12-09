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

    def spares(self, node: Node) -> bool:
        """Whether a change to the whole of ``node`` is left out, whatever the change is: for the
        mutant a tool of the language made by itself, which the Forja only hears of afterwards."""
        return self._rules.expression(node) or self.keeps(node)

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


# -- JavaScript and TypeScript -------------------------------------------------------------------

SCRIPT_FUNCTIONS = frozenset(
    {
        "function_declaration",
        "generator_function_declaration",
        "method_definition",
        "arrow_function",
        "function_expression",
        "generator_function",
    }
)
SCRIPT_LOOPS = frozenset({"for_statement", "for_in_statement", "while_statement", "do_statement"})
SCRIPT_CASES = frozenset({"switch_case", "switch_default"})
SCRIPT_CLAUSES = frozenset({"else_clause", "catch_clause", "finally_clause"})
# a variable or a field named after the log it writes to, and what writes a line of it, by how
# its name starts (``info``, ``warning``, ``errorOnce``). As in Go, the name of the method alone
# says nothing: ``ledger.log(...)`` may be what the code is for
SCRIPT_LOGGERS = frozenset({"log", "logger"})
SCRIPT_LOG_LINES = ("log", "debug", "info", "warn", "error", "trace")
SCRIPT_OUTPUTS = frozenset({"process.stdout", "process.stderr"})  # what ``print`` is in Python
# the namespaces of Closure, which the appendix names for JavaScript
SCRIPT_NAMESPACES = frozenset(
    {("goog", "require"), ("goog", "provide"), ("goog", "module"), ("module", "register")}
)
SCRIPT_TIMERS = frozenset({"setTimeout", "setInterval"})
SCRIPT_ERRORS = ("Error", "Exception")  # how the name of what makes an error ends
SCRIPT_FIELDS = frozenset({"public_field_definition", "field_definition"})
SCRIPT_PARAMETERS = frozenset({"required_parameter", "optional_parameter"})
SCRIPT_WRAPPERS = frozenset({"await_expression", "parenthesized_expression"})
SCRIPT_LENGTHS = frozenset({"length", "size"})  # never below zero, as ``len`` in Go


def _script_callee(call: Node | None) -> tuple[str, str]:
    """Who is called, as ``(owner, name)``: ``("console", "log")``, ``("this.logger", "info")``,
    ``("", "setTimeout")``. The owner is the whole text the method is called on. Empty names for
    what is no call of a name."""
    function = _child(call, "function")
    if function is None:
        return "", ""
    if function.type == "identifier":
        return "", _text(function)
    if function.type != "member_expression":
        return "", ""
    return _text(_child(function, "object")), _text(_child(function, "property"))


def _script_arid_call(owner: str, name: str) -> bool:
    """A call nothing a unit test looks at depends on: a line of a log or of the console, what
    is written to the standard output, a namespace of Closure, an ``assert``."""
    last = owner.rpartition(".")[2]
    if owner == "console" or owner == "assert" or (owner, name) == ("", "assert"):
        return True
    if last.lower() in SCRIPT_LOGGERS:
        return name.lower().startswith(SCRIPT_LOG_LINES)
    return (owner in SCRIPT_OUTPUTS and name == "write") or (owner, name) in SCRIPT_NAMESPACES


def _script_timer(owner: str, name: str) -> bool:
    return owner == "" and name in SCRIPT_TIMERS


def _script_call_of(statement: Node) -> Node | None:
    """The call a statement is, and nothing else (awaited or in parentheses, it is the same
    call); else ``None``."""
    if statement.type != "expression_statement":
        return None
    value = statement.named_children[0]
    while value.type in SCRIPT_WRAPPERS:
        value = value.named_children[0]
    return value if value.type == "call_expression" else None


def _script_statements(node: Node | None) -> list[Node]:
    """What a body holds: the statements of a block, comments left out, or the one statement of
    a body with no braces; none for no body."""
    if node is None:
        return []
    if node.type != "statement_block":
        return [node]
    return [child for child in node.named_children if child.type != "comment"]


def _script_returned(body: list[Node]) -> Node | None:
    """What a body returns, when returning it is all the body does."""
    if [statement.type for statement in body] != ["return_statement"]:
        return None
    returned = body[0].named_children
    return returned[0] if len(returned) == 1 else None


def _script_cache_lookup(node: Node) -> bool:
    """``if (cache.has(key)) return cache.get(key)`` and ``if (key in cache) return cache[key]``:
    the lookup of a cache, in the two forms JavaScript gives the one the appendix shows for Go.
    Without it the program computes the value again and answers the same."""
    if _child(node, "alternative") is not None:
        return False
    returned = _script_returned(_script_statements(_child(node, "consequence")))
    asked = next(iter(_named(node, "condition")), None)
    return _script_has_and_get(asked, returned) or _script_in_and_index(asked, returned)


def _script_has_and_get(asked: Node | None, returned: Node | None) -> bool:
    """``m.has(k)`` asked and ``m.get(k)`` returned, of the same map and the same key."""
    owner, name = _script_callee(asked)
    same_key = _text(_child(asked, "arguments")) == _text(_child(returned, "arguments"))
    gets = _script_callee(returned) == (owner, "get")
    return name == "has" and owner != "" and gets and same_key


def _script_in_and_index(asked: Node | None, returned: Node | None) -> bool:
    """``k in m`` asked and ``m[k]`` returned, of the same object and the same key."""
    return (
        _text(_child(asked, "operator")) == "in"
        and _text(_child(asked, "right")) == _text(_child(returned, "object"))
        and _text(_child(asked, "left")) == _text(_child(returned, "index"))
    )


def _script_main(node: Node) -> bool:
    """``if (require.main === module)``: what ``if __name__ == "__main__"`` is in Python. It only
    runs when the file is the program, never inside a test."""
    condition = _child(node, "condition")
    sides = _text(condition).strip("()").replace(" ", "")
    return sides in {"require.main===module", "module===require.main"}


def _script_parameter(node: Node) -> bool:
    """A parameter of a function, with the value it has when none is given: that value is what
    the appendix leaves alone, for Python. TypeScript has a node of its own for a parameter; in
    JavaScript the one with a value is an assignment right under the list of parameters."""
    if node.type in SCRIPT_PARAMETERS:
        return True
    parent = node.parent
    return node.type == "assignment_pattern" and _kind(parent) == "formal_parameters"


def _kind(node: Node | None) -> str:
    return "" if node is None else node.type


def _script_length(node: Node | None) -> bool:
    """``xs.length`` and ``seen.size``. Only a member access has a property."""
    return _text(_child(node, "property")) in SCRIPT_LENGTHS


class ScriptRules:
    """The rules of JavaScript and of TypeScript: the general ones of the appendix in the form
    the language gives them, the ones the appendix has for JavaScript, and the ones it has for
    another language where JavaScript has the same thing (the default value of a parameter and
    the main check of Python, the text of an exception of Java, the length against zero of Go).
    Three of the appendix need no rule, because the tool that makes the mutants of these languages
    makes none there: ``==`` is never changed into ``===`` or back, and neither an import nor a
    type holds a mutant."""

    def statement(self, node: Node) -> bool:
        kind = node.type
        if kind in SCRIPT_FIELDS:
            return True
        if kind == "if_statement":
            return _script_cache_lookup(node) or _script_main(node)
        call = _script_call_of(node)
        return call is not None and _script_arid_call(*_script_callee(call))

    def expression(self, node: Node) -> bool:
        kind = node.type
        if kind == "call_expression":
            owner, name = _script_callee(node)
            return _script_arid_call(owner, name) or _script_timer(owner, name)
        if kind == "new_expression":
            return _text(_child(node, "constructor")).endswith(SCRIPT_ERRORS)
        return _script_parameter(node)

    def bodies(self, node: Node) -> list[Node] | None:
        kind = node.type
        if kind == "if_statement" or kind == "try_statement":
            fields = ("consequence", "alternative", "body", "handler", "finalizer")
            parts = [_child(node, field) for field in fields]
            return [part for part in parts if part is not None]
        if kind in SCRIPT_LOOPS:
            return _script_statements(_child(node, "body"))
        if kind == "switch_statement":
            return [case for case in _named(node, "body") if case.type in SCRIPT_CASES]
        if kind in SCRIPT_CASES:
            # the ``break`` that ends a case does nothing of its own: Go needs none
            inside = node.children_by_field_name("body")
            return [statement for statement in inside if statement.type != "break_statement"]
        if kind == "catch_clause" or kind == "finally_clause":
            return _script_statements(_child(node, "body"))
        if kind == "else_clause":
            return [child for child in node.named_children if child.type != "comment"]
        if kind == "statement_block":
            return _script_statements(node)
        return None

    def boundary(self, node: Node) -> bool:
        return node.type in SCRIPT_FUNCTIONS

    def removal(self, node: Node) -> bool:
        """The body of a function is not emptied: it is of the declaration, which the appendix
        leaves alone. Nor is the statement that only starts a timer taken out, as in Go."""
        parent = node.parent
        if node.type == "statement_block" and parent is not None:
            return parent.type in SCRIPT_FUNCTIONS
        call = _script_call_of(node)
        return call is not None and _script_timer(*_script_callee(call))

    def change(self, leaf: Node, mutant: str) -> bool:
        """The length of anything is never below zero: a comparison of ``length`` or ``size``
        with ``0`` is not changed into one that is always true or never true, on either side."""
        left, right = _child(leaf.parent, "left"), _child(leaf.parent, "right")
        if _script_length(left) and _text(right) == "0":
            return mutant in {"<", ">="}
        if _text(left) == "0" and _script_length(right):
            return mutant in {">", "<="}
        return False


# -- Java ----------------------------------------------------------------------------------------

# what has a body, or more than one: an ``if``, a loop, a ``try``, a ``synchronized``
JAVA_COMPOUNDS = frozenset(
    {
        "if_statement",
        "for_statement",
        "enhanced_for_statement",
        "while_statement",
        "do_statement",
        "try_statement",
        "try_with_resources_statement",
        "synchronized_statement",
    }
)
JAVA_COMMENTS = frozenset({"line_comment", "block_comment"})
# a variable or a field named after the log it writes to (``log``, ``LOG``, ``this.logger``), and
# what writes a line of it, by how its name starts: the levels of SLF4J and of Log4j (``warn``,
# ``fatal``) and the ones of ``java.util.logging`` (``warning``, ``finest``, ``severe``). As in
# Go, the name of the method alone says nothing: ``ledger.log(...)`` may be what the code is for
JAVA_LOGGERS = frozenset({"log", "logger"})
JAVA_LOG_LINES = (
    "log",
    "trace",
    "debug",
    "info",
    "warn",
    "error",
    "fatal",
    "fine",
    "config",
    "severe",
)
JAVA_OUTPUTS = frozenset({"System.out", "System.err"})  # what ``print`` is in Python
# who makes an error out of a text, by how the name of its class ends
JAVA_ERRORS = ("Exception", "Error")
# what is made with room for so many: the number says how much memory, not what is done
JAVA_SIZED = frozenset(
    {
        "ArrayList",
        "ArrayDeque",
        "HashMap",
        "HashSet",
        "LinkedHashMap",
        "LinkedHashSet",
        "PriorityQueue",
        "StringBuilder",
        "StringBuffer",
        "Vector",
    }
)
# the methods of ``java.lang.Object`` the appendix names, which are usually generated
JAVA_OBJECT_METHODS = frozenset({"equals", "hashCode", "clone", "toString"})
JAVA_GUICE_MODULES = frozenset({"AbstractModule", "PrivateModule"})
JAVA_LENGTHS = frozenset({"size", "length"})  # never below zero, as ``len`` in Go
JAVA_BOUNDARIES = frozenset({"lambda_expression", "class_body"})
_JAVA_BODIES = ("consequence", "alternative", "body")


def _java_callee(call: Node) -> tuple[str, str]:
    """Who is called, as ``(owner, name)``: ``("LOG", "info")``, ``("this.logger", "debug")``,
    ``("System.out", "println")``, ``("", "record")``. The owner is the whole text the method is
    called on. Empty names for what is no call."""
    if call.type != "method_invocation":
        return "", ""
    return _text(_child(call, "object")), _text(_child(call, "name"))


def _java_arid_call(owner: str, name: str) -> bool:
    """A call nothing a unit test looks at depends on: a line of a log, what is written to the
    standard output, a sleep."""
    last = owner.rpartition(".")[2]
    if last.lower() in JAVA_LOGGERS:
        return name.lower().startswith(JAVA_LOG_LINES)
    if owner in JAVA_OUTPUTS:
        return True
    return name == "sleep" and (owner == "Thread" or "TimeUnit" in owner.split("."))


def _java_type_name(node: Node | None) -> str:
    """The name of the class an object is made of, without its package and its type arguments."""
    return _text(node).partition("<")[0].rpartition(".")[2].strip()


def _java_statements(node: Node | None) -> list[Node]:
    """What a body holds: the statements of a block, comments left out, or the one statement of
    a body with no braces; none for no body."""
    if node is None:
        return []
    if node.type != "block":
        return [node]
    return [child for child in node.named_children if child.type not in JAVA_COMMENTS]


def _java_cache_lookup(node: Node) -> bool:
    """``if (cache.containsKey(key)) return cache.get(key);``: the lookup of a cache, in the form
    Java gives the one the appendix shows for Go. Without it the program computes the value again
    and answers the same."""
    if _child(node, "alternative") is not None:
        return False
    body = _java_statements(_child(node, "consequence"))
    if [statement.type for statement in body] != ["return_statement"]:
        return False
    returned = body[0].named_children
    asked = _named(node, "condition")
    if len(returned) != 1 or not asked:
        return False
    owner, name = _java_callee(asked[0])
    same_key = _text(_child(asked[0], "arguments")) == _text(_child(returned[0], "arguments"))
    return (
        name == "containsKey"
        and owner != ""
        and _java_callee(returned[0]) == (owner, "get")
        and same_key
    )


def _java_generated(node: Node) -> bool:
    """A method of ``java.lang.Object`` that is usually generated, or the ``configure`` of a Guice
    module: the appendix leaves both alone."""
    name = _text(_child(node, "name"))
    if name in JAVA_OBJECT_METHODS:
        return True
    # the class around the body the method is in; only a class has what it extends
    extended = _java_type_name(_child(_parent(_parent(node)), "superclass"))
    return name == "configure" and extended.removeprefix("extends").strip() in JAVA_GUICE_MODULES


def _parent(node: Node | None) -> Node | None:
    return None if node is None else node.parent


def _java_length(node: Node | None) -> bool:
    """``xs.size()``, ``text.length()`` and ``array.length``: only a call has a name, and only
    the access to a field has a field."""
    name, field = _text(_child(node, "name")), _text(_child(node, "field"))
    return name in JAVA_LENGTHS or field == "length"


class JavaRules:
    """The rules of Java: the general ones of the appendix in the form the language gives them,
    the ones the appendix has for Java, and the ones it has for another language where Java has
    the same thing (the ``assert`` and the ``print`` of Python, the length against zero of Go).
    The ones on what is never taken out for the compiler error it would leave (a declaration, a
    ``throw``, a ``catch``) need no rule: the tool that makes the mutants of Java takes none of
    them out. Nor does it change ``<`` into ``!=``."""

    def statement(self, node: Node) -> bool:
        kind = node.type
        if kind == "assert_statement":
            return True
        if kind == "method_declaration":
            return _java_generated(node)
        if kind == "if_statement":
            return _java_cache_lookup(node)
        if kind != "expression_statement":
            return False
        return _java_arid_call(*_java_callee(node.named_children[0]))

    def expression(self, node: Node) -> bool:
        if node.type == "method_invocation":
            return _java_arid_call(*_java_callee(node))
        if node.type != "object_creation_expression":
            return False
        made = _java_type_name(_child(node, "type"))
        return made.endswith(JAVA_ERRORS) or made in JAVA_SIZED

    def bodies(self, node: Node) -> list[Node] | None:
        kind = node.type
        if kind in JAVA_COMPOUNDS:
            parts = [_child(node, field) for field in _JAVA_BODIES]
            clauses = [
                c for c in node.named_children if c.type in {"catch_clause", "finally_clause"}
            ]
            return [part for part in parts if part is not None] + clauses
        if kind == "switch_expression":
            return list(_named(node, "body"))
        if kind in {"switch_block_statement_group", "switch_rule"}:
            # the ``break`` that ends a case does nothing of its own: Go needs none
            return [
                child
                for child in node.named_children
                if child.type not in JAVA_COMMENTS | {"switch_label", "break_statement"}
            ]
        if kind == "catch_clause":
            return _java_statements(_child(node, "body"))
        if kind == "finally_clause":
            return [child for child in node.named_children if child.type not in JAVA_COMMENTS]
        if kind == "block":
            return _java_statements(node)
        return None

    def boundary(self, node: Node) -> bool:
        return node.type in JAVA_BOUNDARIES

    def removal(self, node: Node) -> bool:
        return False

    def change(self, leaf: Node, mutant: str) -> bool:
        """The length of anything is never below zero: a comparison of ``size()`` or ``length``
        with ``0`` is not changed into one that is always true or never true, on either side."""
        left, right = _child(leaf.parent, "left"), _child(leaf.parent, "right")
        if _java_length(left) and _text(right) == "0":
            return mutant in {"<", ">="}
        if _text(left) == "0" and _java_length(right):
            return mutant in {">", "<="}
        return False


# -- C# ------------------------------------------------------------------------------------------

# what has a body, or more than one: an ``if``, a loop, a ``try``, a ``using``, a ``lock``
CSHARP_COMPOUNDS = frozenset(
    {
        "if_statement",
        "for_statement",
        "foreach_statement",
        "while_statement",
        "do_statement",
        "try_statement",
        "using_statement",
        "lock_statement",
    }
)
CSHARP_CLAUSES = frozenset({"catch_clause", "finally_clause"})
# what holds code of its own: a function written inside an expression or inside another, and the
# members of a class
CSHARP_BOUNDARIES = frozenset(
    {
        "lambda_expression",
        "anonymous_method_expression",
        "local_function_statement",
        "declaration_list",
    }
)
# whose body is of the declaration, which the appendix leaves alone
CSHARP_FUNCTIONS = frozenset(
    {
        "method_declaration",
        "constructor_declaration",
        "destructor_declaration",
        "operator_declaration",
        "conversion_operator_declaration",
        "accessor_declaration",
        "local_function_statement",
        "lambda_expression",
        "anonymous_method_expression",
    }
)
# a variable or a field named after the log it writes to (``log``, ``_logger``, ``this.Logger``,
# the ``Log`` of Serilog), and what writes a line of it, by how its name starts: ``LogWarning``
# of ``ILogger``, the levels of Serilog (``Information``, ``Verbose``), of NLog and of log4net
# (``Info``, ``Warn``, ``Fatal``). As in Go, the name of the method alone says nothing:
# ``ledger.Log(...)`` may be what the code is for
CSHARP_LOGGERS = frozenset({"log", "logger"})
CSHARP_LOG_LINES = ("log", "trace", "debug", "info", "warn", "error", "fatal", "verbose")
# what ``print`` is in Python: what is written to the console
CSHARP_OUTPUTS = frozenset({"Console", "Console.Out", "Console.Error"})
# of ``System.Diagnostics``: the lines of a trace, and ``Debug.Assert``, the ``assert`` of C#
CSHARP_DIAGNOSTICS = frozenset({"Debug", "Trace"})
CSHARP_WAITS = frozenset({("Thread", "Sleep"), ("Task", "Delay")})
CSHARP_ERRORS = ("Exception",)  # how the name of the class of an error ends
# what is made with room for so many: the number says how much memory, not what is done
CSHARP_SIZED = frozenset(
    {
        "List",
        "Dictionary",
        "HashSet",
        "Queue",
        "Stack",
        "SortedList",
        "PriorityQueue",
        "StringBuilder",
    }
)
# the methods of ``System.Object`` that are usually generated, as the ones the appendix names
# for Java
CSHARP_OBJECT_METHODS = frozenset({"Equals", "GetHashCode", "ToString"})
# what a Guice module is in C#: the module of Autofac and the one of Ninject, whose ``Load``
# only says what is bound to what
CSHARP_MODULES = frozenset({"Module", "NinjectModule"})
CSHARP_LENGTHS = frozenset({"Count", "Length"})  # never below zero, as ``len`` in Go
CSHARP_WRAPPERS = frozenset({"await_expression", "parenthesized_expression"})
_CSHARP_BODIES = ("consequence", "alternative", "body")


def _csharp_name(node: Node | None) -> str:
    """A name without its type arguments and without what it is a member of."""
    return _text(node).partition("<")[0].rpartition(".")[2].strip()


def _csharp_callee(call: Node | None) -> tuple[str, str]:
    """Who is called, as ``(owner, name)``: ``("_logger", "LogWarning")``, ``("this.log",
    "Info")``, ``("Console", "WriteLine")``, ``("", "Record")``. The owner is the whole text the
    method is called on, and the same when it is called only if there is one (``log?.Info()``).
    Empty names for what is no call of a name."""
    function = _child(call, "function")  # only a call has one
    if function is None:
        return "", ""
    if function.type == "conditional_access_expression":
        bound = [c for c in function.named_children if c.type == "member_binding_expression"]
        called = _csharp_name(_child(bound[0], "name")) if bound else ""
        return _text(_child(function, "condition")), called
    if function.type != "member_access_expression":
        return "", _csharp_name(function)
    return _text(_child(function, "expression")), _csharp_name(_child(function, "name"))


def _csharp_arid_call(owner: str, name: str) -> bool:
    """A call nothing a unit test looks at depends on: a line of a log or of a trace, what is
    written to the console, an assertion of ``Debug``, a wait."""
    # ``_logger`` and ``logger!`` are the same logger: the mark of a field, and the promise that
    # there is one
    last = owner.rpartition(".")[2].strip("_!")
    if last.lower() in CSHARP_LOGGERS:
        return name.lower().startswith(CSHARP_LOG_LINES)
    if owner in CSHARP_OUTPUTS:
        return name.startswith("Write")
    return owner in CSHARP_DIAGNOSTICS or (owner, name) in CSHARP_WAITS


def _csharp_call_of(statement: Node) -> Node | None:
    """The call a statement is, and nothing else (awaited or in parentheses, it is the same
    call); else ``None``."""
    if statement.type != "expression_statement":
        return None
    value = statement.named_children[0]
    while value.type in CSHARP_WRAPPERS:
        value = value.named_children[0]
    return value if value.type == "invocation_expression" else None


def _csharp_statements(node: Node | None) -> list[Node]:
    """What a body holds: the statements of a block, comments left out, or the one statement of
    a body with no braces; none for no body."""
    if node is None:
        return []
    if node.type != "block":
        return [node]
    return [child for child in node.named_children if child.type != "comment"]


def _csharp_returned(node: Node) -> Node | None:
    """What an ``if`` with no ``else`` returns, when returning it is all its body does."""
    if _child(node, "alternative") is not None:
        return None
    body = _csharp_statements(_child(node, "consequence"))
    if [statement.type for statement in body] != ["return_statement"]:
        return None
    returned = body[0].named_children
    return returned[0] if len(returned) == 1 else None


def _csharp_cache_lookup(node: Node) -> bool:
    """``if (cache.TryGetValue(key, out var v)) return v;`` and ``if (cache.ContainsKey(key))
    return cache[key];``: the lookup of a cache, in the two forms C# gives the one the appendix
    shows for Go. Without it the program computes the value again and answers the same."""
    returned = _csharp_returned(node)
    asked = _child(node, "condition")
    owner, name = _csharp_callee(asked)
    if returned is None or owner == "":
        return False
    given = _named(asked, "arguments")
    if name == "TryGetValue":
        out = _text(given[1]).split() if len(given) == 2 else []
        return out[:1] == ["out"] and out[-1] == _text(returned)
    key = _text(_child(returned, "subscript")).strip("[]")
    return (
        name == "ContainsKey"
        and returned.type == "element_access_expression"
        and _text(_child(returned, "expression")) == owner
        and [_text(argument) for argument in given] == [key]
    )


def _csharp_generated(node: Node) -> bool:
    """A method of ``System.Object`` that is usually generated, or the ``Load`` of a module of
    Autofac or of Ninject: what the appendix leaves alone in Java, in the form C# gives it."""
    name = _text(_child(node, "name"))
    if name in CSHARP_OBJECT_METHODS:
        return True
    # the class around the list of members the method is in
    holder = _parent(_parent(node))
    bases = [] if holder is None else [c for c in holder.named_children if c.type == "base_list"]
    extended = {_csharp_name(base) for found in bases for base in found.named_children}
    return name == "Load" and bool(extended & CSHARP_MODULES)


def _csharp_length(node: Node | None) -> bool:
    """``xs.Count``, ``text.Length`` and ``xs.Count()``: a call is asked by what it calls."""
    if node is not None and node.type == "invocation_expression":
        node = _child(node, "function")
    return _text(_child(node, "name")) in CSHARP_LENGTHS


class CSharpRules:
    """The rules of C#. The appendix has none for it: these are the general ones in the form the
    language gives them, and the ones it has for another language where C# has the same thing
    (the methods of ``Object`` and the module of Guice of Java, the ``assert`` and the ``print``
    of Python, the lookup of a cache and the length against zero of Go). The ones on what is
    never taken out for the compiler error it would leave (a declaration, a ``return`` with a
    value, an assignment) need no rule: the tool that makes the mutants of C# takes none of them
    out, and it makes no mutant in a value that has to be a constant, as the default value of a
    parameter is. Nor does it change ``<`` into ``!=``."""

    def statement(self, node: Node) -> bool:
        kind = node.type
        if kind == "method_declaration":
            return _csharp_generated(node)
        if kind == "if_statement":
            return _csharp_cache_lookup(node)
        call = _csharp_call_of(node)
        return call is not None and _csharp_arid_call(*_csharp_callee(call))

    def expression(self, node: Node) -> bool:
        if node.type == "invocation_expression":
            return _csharp_arid_call(*_csharp_callee(node))
        if node.type != "object_creation_expression":
            return False
        made = _csharp_name(_child(node, "type"))
        return made.endswith(CSHARP_ERRORS) or made in CSHARP_SIZED

    def bodies(self, node: Node) -> list[Node] | None:
        kind = node.type
        if kind == "lock_statement":  # what it holds has no name: it comes after what is locked
            return node.named_children[1:]
        if kind in CSHARP_COMPOUNDS:
            parts = [_child(node, field) for field in _CSHARP_BODIES]
            clauses = [c for c in node.named_children if c.type in CSHARP_CLAUSES]
            return [part for part in parts if part is not None] + clauses
        if kind == "switch_statement":
            return [s for s in _named(node, "body") if s.type == "switch_section"]
        if kind == "switch_section":
            # the ``break`` that ends a section does nothing of its own: Go needs none
            return [
                child
                for child in node.named_children
                if child.type.endswith(("_statement", "block")) and child.type != "break_statement"
            ]
        if kind == "catch_clause":
            return _csharp_statements(_child(node, "body"))
        if kind == "finally_clause":
            return [child for child in node.named_children if child.type == "block"]
        if kind == "block":
            return _csharp_statements(node)
        return None

    def boundary(self, node: Node) -> bool:
        return node.type in CSHARP_BOUNDARIES

    def removal(self, node: Node) -> bool:
        """The body of a function is not emptied: it is of the declaration, which the appendix
        leaves alone."""
        parent = node.parent
        return node.type == "block" and parent is not None and parent.type in CSHARP_FUNCTIONS

    def change(self, leaf: Node, mutant: str) -> bool:
        """The length of anything is never below zero: a comparison of ``Count`` or ``Length``
        with ``0`` is not changed into one that is always true or never true, on either side."""
        left, right = _child(leaf.parent, "left"), _child(leaf.parent, "right")
        if _csharp_length(left) and _text(right) == "0":
            return mutant in {"<", ">="}
        if _text(left) == "0" and _csharp_length(right):
            return mutant in {">", "<="}
        return False


# -- Python --------------------------------------------------------------------------------------

PYTHON_IMPORTS = frozenset({"import_statement", "import_from_statement", "future_import_statement"})
# what has a body, or more than one: an ``if``, a loop, a ``try``, a ``with``
PYTHON_COMPOUNDS = frozenset(
    {"if_statement", "for_statement", "while_statement", "try_statement", "with_statement"}
)
# what comes after the first body of a compound statement, each with a body of its own
PYTHON_CLAUSES = frozenset(
    {"elif_clause", "else_clause", "except_clause", "except_group_clause", "finally_clause"}
)
# a variable or an attribute named after the log it writes to (``log``, ``LOG``, ``self._logger``)
# or the module itself (``logging.info``), and what writes a line of it, by how its name starts:
# the levels of ``logging`` (``warning``, ``exception``, ``critical``). As in Go, the name of the
# method alone says nothing: ``ledger.log(...)`` may be what the code is for
PYTHON_LOGGERS = frozenset({"log", "logger", "logging"})
PYTHON_LOG_LINES = ("log", "debug", "info", "warn", "error", "exception", "critical", "fatal")
PYTHON_OUTPUTS = frozenset({"sys.stdout", "sys.stderr"})  # what ``print`` writes to
# who ``sleep`` is called on: nobody (``from time import sleep``), ``time`` or ``asyncio``
PYTHON_SLEEPERS = frozenset({"", "time", "asyncio"})
PYTHON_ERRORS = ("Error", "Exception")  # how the name of the class of an error ends
# the methods of ``object`` that say what an object is equal to and how it is shown, as the ones
# the appendix names for Java
PYTHON_OBJECT_METHODS = frozenset({"__eq__", "__hash__", "__repr__", "__str__"})
PYTHON_PARAMETERS = frozenset({"default_parameter", "typed_default_parameter"})
PYTHON_WRAPPERS = frozenset({"await", "parenthesized_expression"})
_PYTHON_MAIN = frozenset({'__name__=="__main__"', '"__main__"==__name__'})


def _python_callee(call: Node | None) -> tuple[str, str]:
    """Who is called, as ``(owner, name)``: ``("self._logger", "info")``, ``("logging",
    "warning")``, ``("", "print")``. The owner is the whole text the method is called on. Empty
    names for what is no call of a name."""
    function = _child(call, "function")
    kind = _kind(function)
    if kind == "identifier":
        return "", _text(function)
    if kind == "attribute":
        return _text(_child(function, "object")), _text(_child(function, "attribute"))
    return "", ""


def _python_arid_call(owner: str, name: str) -> bool:
    """A call nothing a unit test looks at depends on: a line of a log, what is written to the
    standard output, a sleep, the definition of a flag of the program."""
    last = owner.rpartition(".")[2]
    if last.strip("_").lower() in PYTHON_LOGGERS:
        return name.lower().startswith(PYTHON_LOG_LINES)
    if (owner, name) == ("", "print") or (owner in PYTHON_OUTPUTS and name == "write"):
        return True
    if name == "sleep":
        return owner in PYTHON_SLEEPERS
    # the flags of absl (what gflags is in Python) and the arguments of ``argparse``
    return (last == "flags" and name.startswith("DEFINE_")) or name == "add_argument"


def _python_call_of(statement: Node) -> Node | None:
    """The call a statement is, and nothing else (awaited or in parentheses, it is the same
    call); else ``None``."""
    if statement.type != "expression_statement":
        return None
    value = statement.named_children[0]
    while value.type in PYTHON_WRAPPERS:
        value = value.named_children[0]
    return value if value.type == "call" else None


def _python_statements(inside: list[Node]) -> list[Node]:
    """The statements among what a block holds: the comments are left out."""
    return [child for child in inside if child.type != "comment"]


def _python_main(node: Node) -> bool:
    """``if __name__ == "__main__":``, which the appendix names: it only runs when the file is
    the program, never inside a test."""
    sides = _text(_child(node, "condition")).strip("()").replace(" ", "").replace("'", '"')
    return sides in _PYTHON_MAIN


def _python_cache_lookup(node: Node) -> bool:
    """``if key in cache: return cache[key]``: the lookup of a cache, in the form Python gives
    the one the appendix shows for Go. Without it the program computes the value again and
    answers the same."""
    asked = _child(node, "condition")
    body = _python_statements(_named(node, "consequence"))
    if node.children_by_field_name("alternative") or asked is None:
        return False
    if [statement.type for statement in body] != ["return_statement"]:
        return False
    returned, sides = body[0].named_children, asked.named_children
    # one value returned, and one thing asked of another: ``a in b in c`` is no lookup
    if len(returned) != 1 or len(sides) != 2:
        return False
    # only a subscript has a value and a key: anything else returned matches neither
    keys = returned[0].children_by_field_name("subscript")
    return (
        asked.type == "comparison_operator"
        and asked.children[1].type == "in"
        and _text(sides[1]) == _text(_child(returned[0], "value"))
        and [_text(key) for key in keys] == [_text(sides[0])]
    )


def _python_length(node: Node | None) -> bool:
    """``len(x)``: never below zero."""
    return node is not None and node.type == "call" and _python_callee(node) == ("", "len")


class PythonRules:
    """The rules of Python: the general ones of the appendix in the form the language gives
    them, the ones the appendix has for Python (the main check, ``print``, ``assert`` and the
    default value of a parameter), and the ones it has for another language where Python has the
    same thing (the methods of ``Object`` and the text of an exception of Java, the lookup of a
    cache and the length against zero of Go). The ones on what is never taken out for the error
    it would leave need no rule: the tool that makes the mutants of Python takes no statement
    out."""

    def statement(self, node: Node) -> bool:
        kind = node.type
        # ``pass`` is the body with nothing in it
        if kind in PYTHON_IMPORTS or kind in {"assert_statement", "pass_statement"}:
            return True
        if kind == "function_definition":
            return _text(_child(node, "name")) in PYTHON_OBJECT_METHODS
        if kind == "if_statement":
            return _python_main(node) or _python_cache_lookup(node)
        call = _python_call_of(node)
        return call is not None and _python_arid_call(*_python_callee(call))

    def expression(self, node: Node) -> bool:
        if node.type in PYTHON_PARAMETERS:
            return True
        if node.type != "call":
            return False
        owner, name = _python_callee(node)
        return _python_arid_call(owner, name) or name.endswith(PYTHON_ERRORS)

    def bodies(self, node: Node) -> list[Node] | None:
        kind = node.type
        if kind in PYTHON_COMPOUNDS:
            # the first body, and after it the ``elif``, the ``else``, the ``except``
            parts = [_child(node, "consequence"), _child(node, "body")]
            clauses = [child for child in node.named_children if child.type in PYTHON_CLAUSES]
            return [part for part in parts if part is not None] + clauses
        if kind == "match_statement":
            return [case for case in _named(node, "body") if case.type == "case_clause"]
        if kind in PYTHON_CLAUSES or kind == "case_clause":
            return [child for child in node.named_children if child.type == "block"]
        if kind == "block":
            return _python_statements(node.named_children)
        return None

    def boundary(self, node: Node) -> bool:
        return node.type == "lambda"

    def removal(self, node: Node) -> bool:
        return False

    def change(self, leaf: Node, mutant: str) -> bool:
        """Two changes that leave the same program. The length of anything is never below zero:
        a comparison of ``len(x)`` with ``0`` is not changed into one that is always true or
        never true, on either side, whether it is the operator that changes or the ``0`` that is
        made ``-1``. And in the condition of a ``while``, ``<`` is not changed into ``!=``: what
        the appendix says of the condition of a ``for``, which Python writes that way."""
        compared = leaf.parent
        if compared is None or compared.type != "comparison_operator":
            return False
        sides = compared.named_children
        if len(sides) != 2:  # ``a < b < c``: neither side is alone against the other
            return False
        left, right = sides
        if _python_length(left) and _text(right) == "0":
            return mutant in {"<", ">="} or (leaf == right and mutant == "-1")
        if _text(left) == "0" and _python_length(right):
            return mutant in {">", "<="} or (leaf == left and mutant == "-1")
        loop = compared.parent
        return (
            (_text(leaf), mutant) == ("<", "!=")
            and loop is not None
            and loop.type == "while_statement"
            and _child(loop, "condition") == compared
        )


_SCRIPT = ScriptRules()
RULES: dict[str, Rules] = {
    "go": GoRules(),
    "javascript": _SCRIPT,
    "typescript": _SCRIPT,
    "java": JavaRules(),
    "csharp": CSharpRules(),
    "python": PythonRules(),
}
