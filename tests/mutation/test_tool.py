"""The mutants a tool ran, judged by the method: which of the ones that live are shown, and the
arid nodes of JavaScript and TypeScript, where a mutant that lives is no finding."""

import pytest

from forja.core.reports import MutantStatus, ReportFormat, ToolMutant
from forja.mutation.choice import PER_FILE
from forja.mutation.tool import ranges, shown, unreached

ELEMENTS = ReportFormat.MUTATION_ELEMENTS_JSON
HEAD = "export function f(a: number, b: number, xs: number[], key: string): number {\n"
TAIL = "  return a;\n}\n"


def at(
    source: str,
    target: str,
    operator: str = "ArithmeticOperator",
    replacement: str = "x",
    status: MutantStatus = MutantStatus.SURVIVED,
    path: str = "m.ts",
) -> ToolMutant:
    """The mutant a tool would report for the first ``target`` of ``source``."""
    start = source.index(target)
    end = start + len(target)
    line = source.count("\n", 0, start) + 1
    column = start - (source.rfind("\n", 0, start) + 1) + 1
    end_line = source.count("\n", 0, end) + 1
    end_column = end - (source.rfind("\n", 0, end) + 1) + 1
    return ToolMutant(path, line, column, end_line, end_column, operator, replacement, status)


def changes(source: str, *mutants: ToolMutant, path: str = "m.ts") -> list[str]:
    return [site.description for site, _ in shown(mutants, source, path, "seed", ELEMENTS)]


def alive(
    body: str, target: str, operator: str = "ArithmeticOperator", replacement: str = "x"
) -> list[str]:
    """What is shown of one mutant that lives in ``target``, inside the body of a function."""
    source = HEAD + body + TAIL
    return changes(source, at(source, target, operator, replacement))


def test_the_lines_that_follow_one_another_make_one_run() -> None:
    assert ranges([7, 2, 6, 5, 11, 10, 2]) == [(2, 2), (5, 7), (10, 11)]
    assert ranges([]) == []


def test_a_mutant_that_lives_is_shown_with_its_change() -> None:
    source = HEAD + "  const n = a - b;\n" + TAIL
    mutant = at(source, "a - b", replacement="a + b")

    ((site, status),) = shown([mutant], source, "m.ts", "seed", ELEMENTS)

    assert (site.line, site.description, site.family) == (2, "a - b -> a + b", "AOR")
    assert status is MutantStatus.SURVIVED


def test_a_mutant_no_test_reaches_lives_too() -> None:
    source = HEAD + "  const n = a - b;\n" + TAIL
    mutant = at(source, "a - b", replacement="a + b", status=MutantStatus.UNCOVERED)

    ((_, status),) = shown([mutant], source, "m.ts", "seed", ELEMENTS)

    assert status is MutantStatus.UNCOVERED


@pytest.mark.parametrize("status", [MutantStatus.KILLED, MutantStatus.TIMEOUT])
def test_a_mutant_the_tests_noticed_is_not_shown(status: MutantStatus) -> None:
    source = HEAD + "  const n = a - b;\n" + TAIL

    assert changes(source, at(source, "a - b", status=status)) == []


@pytest.mark.parametrize(
    ("body", "target", "operator", "replacement", "family", "change"),
    [
        ("  const n = a * b;\n", "a * b", "ArithmeticOperator", "a / b", "AOR", "a * b -> a / b"),
        ("  a += b;\n", "a += b", "AssignmentOperator", "a -= b", "AOR", "a += b -> a -= b"),
        ("  a ||= b;\n", "a ||= b", "AssignmentOperator", "a &&= b", "LCR", "a ||= b -> a &&= b"),
        ("  const n = a < b;\n", "a < b", "EqualityOperator", "a <= b", "ROR", "a < b -> a <= b"),
        (
            "  if (a < b) { a = b; }\n",
            "a < b",
            "ConditionalExpression",
            "true",
            "ROR",
            "a < b -> true",
        ),
        ("  const n = a && b;\n", "a && b", "LogicalOperator", "a || b", "LCR", "a && b -> a || b"),
        ("  const n = !a;\n", "!a", "BooleanLiteral", "a", "UOI", "!a -> a"),
        ("  const n = true;\n", "true", "BooleanLiteral", "false", "UOI", "true -> false"),
        ("  const n = -a;\n", "-a", "UnaryOperator", "+a", "UOI", "-a -> +a"),
        ("  a++;\n", "a++", "UpdateOperator", "a--", "UOI", "a++ -> a--"),
        ("  if (a) { a = b; }\n", "{ a = b; }", "BlockStatement", "{}", "SBR", "empty the block"),
        (
            "  store.save(a);\n",
            "store.save(a);",
            "CallExpression",
            ";",
            "SBR",
            "delete store.save(a);",
        ),
        (
            '  switch (key) { case "a": a = 1; break; }\n',
            'case "a": a = 1; break;',
            "ConditionalExpression",
            'case "a":',
            "SBR",
            "empty the block",
        ),
    ],
)
def test_each_operator_of_the_tool_is_of_a_family_of_the_method(
    body: str, target: str, operator: str, replacement: str, family: str, change: str
) -> None:
    source = HEAD + body + TAIL

    ((site, _),) = shown([at(source, target, operator, replacement)], source, "m.ts", "s", ELEMENTS)

    assert (site.family, site.description) == (family, change)


@pytest.mark.parametrize(
    "operator",
    [
        "StringLiteral",
        "ArrayDeclaration",
        "ObjectLiteral",
        "Regex",
        "MethodExpression",
        "OptionalChaining",
        "ArrowFunction",
        "SomethingNew",
    ],
)
def test_an_operator_of_no_family_of_the_method_is_not_looked_at(operator: str) -> None:
    assert alive("  const n = a - b;\n", "a - b", operator) == []


def test_a_statement_of_several_lines_is_shown_by_its_first() -> None:
    assert alive(
        "  store.save(\n    a,\n  );\n", "store.save(\n    a,\n  );", "CallExpression", ";"
    ) == ["delete store.save( ..."]


def test_a_change_of_several_lines_is_shown_in_one() -> None:
    body = "  const n = a -\n    b;\n"

    assert alive(body, "a -\n    b", replacement="a +\n    b") == ["a - ... -> a + ..."]


def test_a_line_shows_one_mutant_of_the_ones_that_live_in_it() -> None:
    source = HEAD + "  const n = a - b > 0 && xs.length > 1;\n" + TAIL
    mutants = [
        at(source, "a - b", replacement="a + b"),
        at(source, "a - b > 0", "EqualityOperator", "a - b >= 0"),
        at(source, "a - b > 0 && xs.length > 1", "LogicalOperator", "a - b > 0 || xs.length > 1"),
    ]

    found = shown(mutants, source, "m.ts", "seed", ELEMENTS)

    assert len(found) == 1
    assert found == shown(list(reversed(mutants)), source, "m.ts", "seed", ELEMENTS)


def test_two_mutants_of_the_same_code_are_shown_the_same_in_whatever_order_they_come() -> None:
    """A tool reports its mutants in the order it finished them, which changes from run to run."""
    source = HEAD + "  if (a > b) {\n    a = b;\n  }\n" + TAIL
    mutants = [
        at(source, "a > b", "ConditionalExpression", "true"),
        at(source, "a > b", "ConditionalExpression", "false"),
        at(source, "a > b", "EqualityOperator", "a >= b"),
        at(source, "a > b", "EqualityOperator", "a <= b"),
    ]

    found = changes(source, *mutants)

    assert found == ["a > b -> false"]  # of the first operator by name, the first change
    assert changes(source, *reversed(mutants)) == found
    assert changes(source, mutants[2], mutants[0], mutants[3], mutants[1]) == found


def test_a_file_shows_seven_mutants_and_no_more() -> None:
    body = "".join(f"  const n{i} = a - {i + 2};\n" for i in range(PER_FILE + 3))
    source = HEAD + body + TAIL
    mutants = [at(source, f"a - {i + 2}", replacement=f"a + {i + 2}") for i in range(PER_FILE + 3)]

    found = shown(mutants, source, "m.ts", "seed", ELEMENTS)

    assert len(found) == PER_FILE
    assert [site.line for site, _ in found] == sorted(site.line for site, _ in found)
    assert found == shown(mutants, source, "m.ts", "seed", ELEMENTS)
    assert found != shown(mutants, source, "m.ts", "another seed", ELEMENTS)


def test_the_mutants_of_another_file_are_not_of_this_one() -> None:
    source = HEAD + "  const n = a - b;\n" + TAIL

    assert changes(source, at(source, "a - b", path="other.ts")) == []


def test_a_mutant_out_of_the_text_is_left_out() -> None:
    source = HEAD + TAIL
    beyond = ToolMutant("m.ts", 40, 1, 40, 5, "ArithmeticOperator", "x", MutantStatus.SURVIVED)
    empty = ToolMutant("m.ts", 2, 3, 2, 3, "ArithmeticOperator", "x", MutantStatus.SURVIVED)

    assert changes(source, beyond, empty) == []


def test_a_mutant_in_the_last_line_of_a_file_that_ends_without_a_line_break_is_looked_at() -> None:
    source = "const f = (a: number, b: number) => a - b;"

    assert changes(source, at(source, "a - b", replacement="a + b")) == ["a - b -> a + b"]


def test_a_file_that_does_not_parse_or_of_no_language_is_an_error() -> None:
    with pytest.raises(SyntaxError):
        shown([], "function (", "m.ts", "seed", ELEMENTS)
    with pytest.raises(ValueError, match="no grammar"):
        shown([], "x", "m.txt", "seed", ELEMENTS)


def test_a_character_of_several_bytes_before_the_mutant_does_not_move_it() -> None:
    source = HEAD + '  const n = "ação" + (a - b);\n' + TAIL

    assert changes(source, at(source, "a - b", replacement="a + b")) == ["a - b -> a + b"]


# -- the arid nodes of JavaScript and TypeScript -------------------------------------------------


@pytest.mark.parametrize(
    "body",
    [
        '  console.log("sum", a - b);\n',
        '  console.error("sum", a - b);\n',
        '  this.logger.info("sum", a - b);\n',
        "  logger.debug(a - b);\n",
        "  log.warn(a - b);\n",
        "  Logger.errorOnce(a - b);\n",
        "  await logger.info(a - b);\n",
        "  process.stdout.write(String(a - b));\n",
        "  process.stderr.write(String(a - b));\n",
        "  assert(a - b);\n",
        "  assert.equal(a - b, 3);\n",
        "  console.assert(a - b);\n",
    ],
)
def test_a_statement_no_unit_test_looks_at_holds_no_finding(body: str) -> None:
    assert alive(body, "a - b") == []
    # nor is the statement itself, taken out, a finding
    statement = body.strip()
    assert alive(body, statement, "CallExpression", ";") == []


def test_a_call_in_parentheses_is_the_same_call() -> None:
    body = "  (console.log(a - b));\n"

    assert alive(body, "(console.log(a - b));", "CallExpression", ";") == []
    assert alive("  (store.save(a));\n", "(store.save(a));", "CallExpression", ";") == [
        "delete (store.save(a));"
    ]


def test_a_namespace_of_closure_taken_out_is_no_finding() -> None:
    for call in ('goog.require("a.b");', 'goog.provide("a.b");', 'goog.module("a.b");'):
        assert alive(f"  {call}\n", call, "CallExpression", ";") == []
    assert alive("  module.register(a);\n", "module.register(a);", "CallExpression", ";") == []


@pytest.mark.parametrize(
    "body",
    [
        "  store.save(a - b);\n",
        "  ledger.log(a - b);\n",  # the name of the method alone says nothing
        "  log.append(a - b);\n",  # a log that is what the code is for
        "  logger.child(a - b);\n",
        "  fs.write(a - b);\n",
        "  out.stdout.write(a - b);\n",  # not the standard output of the process
        "  goog.other(a - b);\n",
        "  const n = new Money(a - b);\n",
        "  const text = String(a - b);\n",
        "  console.log(xs.map((x) => a - b));\n",  # a function handed to a log is no log
        "  setTimeout(() => { store.save(a - b); }, 100);\n",
        "  const e = new ErrorList(a - b);\n",
    ],
)
def test_a_statement_like_any_other_keeps_its_finding(body: str) -> None:
    assert alive(body, "a - b", replacement="a + b") == ["a - b -> a + b"]


@pytest.mark.parametrize(
    "body",
    [
        '  throw new Error("no " + key);\n',
        '  throw new RangeError("no " + key);\n',
        '  const e = new ValidationException("no " + key);\n',
        '  return fail(new TypeError("no " + key));\n',
    ],
)
def test_the_text_of_an_error_holds_no_finding(body: str) -> None:
    assert alive(body, '"no " + key') == []


def test_the_error_itself_taken_out_is_a_finding() -> None:
    body = '  if (a < b) {\n    throw new Error("no " + key);\n  }\n'

    assert alive(body, 'throw new Error("no " + key);', "CallExpression", ";") == [
        'delete throw new Error("no " + key);'
    ]


def test_the_time_of_a_timer_holds_no_finding_and_the_timer_is_not_taken_out() -> None:
    body = "  setTimeout(tick, a * 1000);\n  setInterval(tick, a * 1000 + b);\n"

    assert alive(body, "a * 1000") == []
    assert alive(body, "a * 1000 + b") == []
    assert alive(body, "setTimeout(tick, a * 1000);", "CallExpression", ";") == []
    # a timer of something else is a call like any other
    assert alive("  clock.setTimeout(tick, a * 9);\n", "a * 9", replacement="a / 9") == [
        "a * 9 -> a / 9"
    ]


@pytest.mark.parametrize(
    ("source", "path"),
    [
        ("function f(a: number, on = false): number {\n  return a;\n}\n", "m.ts"),
        ("function f(a: number, on: boolean = false): number {\n  return a;\n}\n", "m.ts"),
        ("const f = (a: number, on = false) => a;\n", "m.ts"),
        ("class A {\n  m(a: number, on = false) {\n    return a;\n  }\n}\n", "m.ts"),
        ("function f(a, on = false) {\n  return a;\n}\n", "m.js"),
        ("const f = (a, on = false) => a;\n", "m.js"),
    ],
)
def test_the_default_value_of_a_parameter_holds_no_finding(source: str, path: str) -> None:
    mutant = at(source, "false", "BooleanLiteral", "true", path=path)

    assert changes(source, mutant, path=path) == []


def test_a_value_given_inside_the_function_keeps_its_finding() -> None:
    assert alive("  const on = false;\n", "false", "BooleanLiteral", "true") == ["false -> true"]
    assert alive("  [a, b = false] = xs;\n", "false", "BooleanLiteral", "true") == ["false -> true"]


@pytest.mark.parametrize(
    ("source", "path"),
    [
        ("class A {\n  on = true;\n}\n", "m.ts"),
        ("class A {\n  private readonly on: boolean = true;\n}\n", "m.ts"),
        ("class A {\n  static on = true;\n}\n", "m.ts"),
        ("class A {\n  on = true;\n}\n", "m.js"),
    ],
)
def test_the_definition_of_a_field_holds_no_finding(source: str, path: str) -> None:
    assert (
        changes(source, at(source, "true", "BooleanLiteral", "false", path=path), path=path) == []
    )


def test_a_function_that_is_the_value_of_a_field_keeps_its_findings() -> None:
    source = "class A {\n  run = (a: number, b: number) => {\n    return a - b;\n  };\n}\n"

    assert changes(source, at(source, "a - b", replacement="a + b")) == ["a - b -> a + b"]


@pytest.mark.parametrize(
    "lookup",
    [
        "  if (cache.has(key)) {\n    return cache.get(key);\n  }\n",
        "  if (cache.has(key)) return cache.get(key);\n",
        "  if (this.cache.has(key)) {\n    return this.cache.get(key);\n  }\n",
        "  if (key in cache) {\n    return cache[key];\n  }\n",
        "  if (key in this.cache) return this.cache[key];\n",
    ],
)
def test_the_lookup_of_a_cache_holds_no_finding(lookup: str) -> None:
    condition = lookup[lookup.index("(") + 1 : lookup.index(")") + (1 if ".has" in lookup else 0)]

    assert alive(lookup, condition, "ConditionalExpression", "false") == []
    if "{" in lookup:
        block = lookup[lookup.index("{") : lookup.rindex("}") + 1]
        assert alive(lookup, block, "BlockStatement", "{}") == []


@pytest.mark.parametrize(
    "body",
    [
        "  if (cache.has(key)) {\n    return other.get(key);\n  }\n",  # another map
        "  if (cache.has(key)) {\n    return cache.get(a);\n  }\n",  # another key
        "  if (cache.has(key)) {\n    return cache.get(key);\n  } else {\n    a = 1;\n  }\n",
        "  if (cache.has(key)) {\n    a = 1;\n    return cache.get(key);\n  }\n",
        "  if (cache.has(key)) {\n    return;\n  }\n",
        "  if (has(key)) {\n    return get(key);\n  }\n",  # no map at all
        "  if (cache.has(key)) {\n    return cache.peek(key);\n  }\n",
        "  if (key in cache) {\n    return other[key];\n  }\n",
        "  if (key in cache) {\n    return cache[a];\n  }\n",
        "  if (key instanceof cache) {\n    return cache[key];\n  }\n",
        "  if (key in cache) {\n    return cache.get(key);\n  }\n",
    ],
)
def test_an_if_that_only_looks_like_the_lookup_of_a_cache_keeps_its_finding(body: str) -> None:
    condition = body[body.index("(") + 1 : body.index(") {")]

    assert alive(body, condition, "ConditionalExpression", "false") == [f"{condition} -> false"]


def test_the_check_of_the_main_module_holds_no_finding() -> None:
    for condition in ("require.main === module", "module === require.main"):
        source = f"if ({condition}) {{\n  main();\n}}\n"

        assert changes(source, at(source, condition, "ConditionalExpression", "false")) == []
        assert changes(source, at(source, "main();", "CallExpression", ";")) == []
    other = "if (require.main === other) {\n  main();\n}\n"
    assert changes(other, at(other, "main();", "CallExpression", ";")) == ["delete main();"]


@pytest.mark.parametrize(
    "body",
    [
        '  if (a < b) {\n    console.log("less");\n  }\n',
        '  if (a < b) console.log("less");\n',
        '  if (a < b) {\n    console.log("less");\n  } else {\n    logger.info("more");\n  }\n',
        '  if (a < b) {\n    console.log("x");\n  } else if (a < b) {\n    log.info("x");\n  }\n',
        "  if (a < b) {\n  }\n",  # nothing in it
        '  if (a < b) {\n    // only this\n    console.log("less");\n  }\n',
        '  for (let i = 0; a < b; i++) {\n    console.log("less");\n  }\n',
        '  for (const x of xs) {\n    if (a < b) console.log("less");\n  }\n',
        '  while (a < b) {\n    console.log("less");\n  }\n',
        '  do {\n    console.log("less");\n  } while (a < b);\n',
        # an ``if`` around a ``try`` is arid when everything in the ``try`` is
        '  if (a < b) {\n    try {\n      console.log("x");\n    } catch (e) {\n'
        "      logger.error(e);\n    }\n  }\n",
        '  if (a < b) {\n    try {\n      console.log("x");\n    } finally {\n'
        '      console.log("y");\n    }\n  }\n',
        '  switch (a < b) {\n    case true:\n      console.log("x");\n      break;\n  }\n',
        '  switch (a < b) {\n    case true:\n      console.log("x");\n      break;\n'
        '    default:\n      logger.info("y");\n  }\n',
        "  switch (a < b) {\n  }\n",
    ],
)
def test_a_compound_statement_with_only_arid_bodies_holds_no_finding(body: str) -> None:
    assert alive(body, "a < b", "EqualityOperator", "a <= b") == []


@pytest.mark.parametrize(
    "body",
    [
        '  if (a < b) {\n    console.log("less");\n    a = b;\n  }\n',
        '  if (a < b) {\n    console.log("less");\n  } else {\n    a = b;\n  }\n',
        '  if (a < b) {\n    console.log("less");\n  } else if (a < b) {\n    a = b;\n  }\n',
        '  for (let i = 0; a < b; i++) {\n    console.log("less");\n    a = b;\n  }\n',
        "  while (a < b) {\n    a = b;\n  }\n",
        '  if (a < b) {\n    try {\n      console.log("x");\n    } catch (e) {\n'
        "      a = b;\n    }\n  }\n",
        '  if (a < b) {\n    try {\n      console.log("x");\n    } finally {\n'
        "      a = b;\n    }\n  }\n",
        "  if (a < b) {\n    try {\n      a = b;\n    } catch (e) {\n"
        "      logger.error(e);\n    }\n  }\n",
        '  switch (a < b) {\n    case true:\n      console.log("x");\n      break;\n'
        "    default:\n      a = b;\n  }\n",
        "  const n = a < b;\n",
    ],
)
def test_a_compound_statement_that_does_something_keeps_its_finding(body: str) -> None:
    assert alive(body, "a < b", "EqualityOperator", "a <= b") == ["a < b -> a <= b"]


@pytest.mark.parametrize(
    ("comparison", "always_or_never", "other"),
    [
        ("xs.length > 0", "xs.length >= 0", "xs.length <= 0"),
        ("xs.length <= 0", "xs.length < 0", "xs.length > 0"),
        ("0 < xs.length", "0 <= xs.length", "0 >= xs.length"),
        ("0 >= xs.length", "0 > xs.length", "0 < xs.length"),
        ("seen.size > 0", "seen.size >= 0", "seen.size <= 0"),
        ("0 < this.items.length", "0 <= this.items.length", "0 >= this.items.length"),
    ],
)
def test_a_length_against_zero_is_not_shown_as_always_or_never_true(
    comparison: str, always_or_never: str, other: str
) -> None:
    body = f"  if ({comparison}) {{\n    a = b;\n  }}\n"

    assert alive(body, comparison, "EqualityOperator", always_or_never) == []
    assert alive(body, comparison, "EqualityOperator", other) == [f"{comparison} -> {other}"]


def test_a_length_against_anything_else_keeps_its_finding() -> None:
    body = "  if (xs.length > a) {\n    a = b;\n  }\n"

    assert alive(body, "xs.length > a", "EqualityOperator", "xs.length >= a") == [
        "xs.length > a -> xs.length >= a"
    ]
    assert alive("  if (a > 0) {\n    a = b;\n  }\n", "a > 0", "EqualityOperator", "a >= 0") == [
        "a > 0 -> a >= 0"
    ]
    # a change the tool wrote in another way is no change of the operator alone
    assert alive(body, "xs.length > a", "EqualityOperator", "a < xs.length") != []


@pytest.mark.parametrize(
    ("comparison", "boundary"),
    [("0 < a", "0 <= a"), ("a < xs.length", "a <= xs.length"), ("0 < xs.width", "0 <= xs.width")],
)
def test_a_zero_or_a_length_alone_is_a_comparison_like_any_other(
    comparison: str, boundary: str
) -> None:
    body = f"  if ({comparison}) {{\n    a = b;\n  }}\n"

    assert alive(body, comparison, "EqualityOperator", boundary) == [f"{comparison} -> {boundary}"]


@pytest.mark.parametrize("replacement", ["xs.length >= 1", "ys.length >= 0", "ys.size >= 1"])
def test_only_the_same_comparison_with_another_operator_is_a_change_of_the_operator(
    replacement: str,
) -> None:
    """``xs.length >= 0`` is left out for being always true. What only starts like the comparison,
    or only ends like it, is another expression, and nothing is known of it."""
    body = "  if (xs.length > 0) {\n    a = b;\n  }\n"

    assert alive(body, "xs.length > 0", "EqualityOperator", replacement) == [
        f"xs.length > 0 -> {replacement}"
    ]


@pytest.mark.parametrize(
    ("source", "body"),
    [
        ("function f(a: number): number {\n  return a;\n}\n", "{\n  return a;\n}"),
        ("const f = (a: number): number => {\n  return a;\n};\n", "{\n  return a;\n}"),
        ("const f = function (a: number) {\n  return a;\n};\n", "{\n  return a;\n}"),
        ("function* f(a: number) {\n  yield a;\n}\n", "{\n  yield a;\n}"),
        ("class A {\n  m(a: number) {\n    return a;\n  }\n}\n", "{\n    return a;\n  }"),
        (
            "class A {\n  constructor(a: number) {\n    this.a = a;\n  }\n}\n",
            "{\n    this.a = a;\n  }",
        ),
    ],
)
def test_the_body_of_a_function_emptied_is_no_finding(source: str, body: str) -> None:
    assert changes(source, at(source, body, "BlockStatement", "{}")) == []


def test_a_block_inside_a_function_emptied_is_a_finding() -> None:
    body = "  for (const x of xs) {\n    a += x;\n  }\n"

    assert alive(body, "{\n    a += x;\n  }", "BlockStatement", "{}") == ["empty the block"]


def test_unreached_lines_are_those_of_a_mutant_no_test_killed_in_any_code_and_no_other_file() -> (
    None
):
    source = HEAD + "  const n = a - b;\n  console.log(a + b);\n" + TAIL
    uncovered = at(source, "a - b", replacement="a + b", status=MutantStatus.UNCOVERED)
    # what StrykerJS says of a mutant in a file no test imports
    arid = at(source, "a + b", replacement="a - b", status=MutantStatus.SURVIVED)

    assert unreached([uncovered, arid], source, "m.ts", ELEMENTS) == frozenset({2, 3})
    # a file whose name comes after the one of the mutant, and one whose name comes before
    assert unreached([uncovered], source, "other.ts", ELEMENTS) == frozenset()
    assert unreached([uncovered], source, "a.ts", ELEMENTS) == frozenset()


@pytest.mark.parametrize("status", [MutantStatus.KILLED, MutantStatus.TIMEOUT])
def test_a_mutant_a_test_killed_is_no_unreached_line(status: MutantStatus) -> None:
    source = HEAD + "  const n = a - b;\n" + TAIL
    mutant = at(source, "a - b", replacement="a + b", status=status)

    assert unreached([mutant], source, "m.ts", ELEMENTS) == frozenset()


def test_a_mutant_of_no_family_is_no_unreached_line() -> None:
    source = HEAD + "  const n = a - b;\n" + TAIL
    mutant = at(source, "a - b", "NoSuchOperator", "a + b", status=MutantStatus.UNCOVERED)

    assert unreached([mutant], source, "m.ts", ELEMENTS) == frozenset()
