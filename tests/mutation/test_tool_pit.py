"""The mutants PIT ran, judged by the method. PIT says the line of a mutant and never the column,
so what it changed is looked for in the line; and the arid nodes of Java, where a mutant that
lives is no finding."""

import dataclasses

import pytest

from forja.core.reports import MutantStatus, ReportFormat, ToolMutant
from forja.mutation.choice import PER_FILE
from forja.mutation.tool import shown, unreached

PIT = ReportFormat.PIT_XML
HEAD = "package com.acme;\n\nclass Calc {\n  int f(int a, int b, java.util.List<Integer> xs) {\n"
TAIL = "    return a;\n  }\n}\n"
FIRST = 5  # the line of the first statement of the body
MATH = ("MathMutator", "Replaced integer subtraction with addition")
BOUNDARY = ("ConditionalsBoundaryMutator", "changed conditional boundary")
NEGATE = ("NegateConditionalsMutator", "negated conditional")


def pit(
    line: int,
    operator: str,
    description: str,
    status: MutantStatus = MutantStatus.SURVIVED,
    index: int = 1,
) -> ToolMutant:
    """A mutant as the reader of PIT gives it: the line, and the index where a column would be."""
    return ToolMutant("Calc.java", line, index, line, index, operator, description, status)


def changes(source: str, *mutants: ToolMutant) -> list[str]:
    return [site.description for site, _ in shown(mutants, source, "Calc.java", "seed", PIT)]


def alive(body: str, operator: str, description: str, line: int = FIRST) -> list[str]:
    """What is shown of one mutant that lives on a line of the body of a method."""
    return changes(HEAD + body + TAIL, pit(line, operator, description))


@pytest.mark.parametrize(
    ("body", "operator", "description", "family", "change"),
    [
        ("    int n = a - b;\n", *MATH, "AOR", "a - b -> a + b"),
        (
            "    a += b;\n",
            "MathMutator",
            "Replaced integer addition with subtraction",
            "AOR",
            "a += b -> Replaced integer addition with subtraction",
        ),
        ("    if (a > b) { a = b; }\n", *BOUNDARY, "ROR", "a > b -> a >= b"),
        ("    if (a > b) { a = b; }\n", *NEGATE, "ROR", "a > b -> a <= b"),
        ("    if (a == b) { a = 2; }\n", *NEGATE, "ROR", "a == b -> a != b"),
        (
            "    if (a > b) { a = b; }\n",
            "RemoveConditionalMutator_ORDER_ELSE",
            "removed conditional - replaced comparison check with false",
            "ROR",
            "a > b -> false",
        ),
        (
            "    if (a == b) { a = 2; }\n",
            "RemoveConditionalMutator_EQUAL_IF",
            "removed conditional - replaced equality check with true",
            "ROR",
            "a == b -> true",
        ),
        (
            "    a++;\n",
            "IncrementsMutator",
            "Changed increment from 1 to -1",
            "UOI",
            "a++ -> Changed increment from 1 to -1",
        ),
        (
            "    int n = -a;\n",
            "InvertNegsMutator",
            "removed negation",
            "UOI",
            "-a -> removed negation",
        ),
        (
            "    record(a);\n",
            "VoidMethodCallMutator",
            "removed call to com/acme/Calc::record",
            "SBR",
            "delete record(a);",
        ),
        (
            "    xs.add(a);\n",
            "NonVoidMethodCallMutator",
            "removed call to java/util/List::add",
            "SBR",
            "delete xs.add(a);",
        ),
    ],
)
def test_each_mutator_of_the_method_has_its_family_and_its_change(
    body: str, operator: str, description: str, family: str, change: str
) -> None:
    source = HEAD + body + TAIL

    ((site, status),) = shown([pit(FIRST, operator, description)], source, "Calc.java", "s", PIT)

    assert (site.line, site.family, site.description) == (FIRST, family, change)
    assert status is MutantStatus.SURVIVED


def test_what_a_method_returns_made_true_or_false_is_shown_on_the_return() -> None:
    source = "class Calc {\n  boolean any(int a) {\n    return a > 0;\n  }\n}\n"
    mutant = pit(
        3,
        "BooleanTrueReturnValsMutator",
        "replaced boolean return with true for com/acme/Calc::any",
    )

    ((site, _),) = shown([mutant], source, "Calc.java", "seed", PIT)

    assert site.family == "UOI"
    assert site.description == "return a > 0; -> replaced boolean return with true"


@pytest.mark.parametrize(
    ("operator", "description", "change"),
    [
        (
            "PrimitiveReturnsMutator",
            "replaced int return with 0 for com/acme/Calc::f",
            "return a; -> replaced int return with 0",
        ),
        (
            "EmptyObjectReturnValsMutator",
            'replaced return value with "" for com/acme/Calc::f',
            'return a; -> replaced return value with ""',
        ),
        (
            "NullReturnValsMutator",
            "replaced return value with null for com/acme/Calc::f",
            "return a; -> replaced return value with null",
        ),
    ],
)
def test_what_a_method_returns_made_zero_empty_or_null_is_shown_on_the_return(
    operator: str, description: str, change: str
) -> None:
    """Of no family of the method, and on because PIT turns them on by itself: they are shown
    with the family of the booleans a method returns."""
    source = HEAD + TAIL

    ((site, _),) = shown([pit(FIRST, operator, description)], source, "Calc.java", "seed", PIT)

    assert (site.family, site.description) == ("UOI", change)


def test_a_mutant_no_test_reaches_lives_too() -> None:
    source = HEAD + "    int n = a - b;\n" + TAIL
    mutant = pit(FIRST, *MATH, status=MutantStatus.UNCOVERED)

    ((_, status),) = shown([mutant], source, "Calc.java", "seed", PIT)

    assert status is MutantStatus.UNCOVERED


@pytest.mark.parametrize("status", [MutantStatus.KILLED, MutantStatus.TIMEOUT])
def test_a_mutant_the_tests_noticed_is_not_shown(status: MutantStatus) -> None:
    source = HEAD + "    int n = a - b;\n" + TAIL

    assert changes(source, pit(FIRST, *MATH, status=status)) == []


@pytest.mark.parametrize(
    ("body", "operator", "description"),
    [
        # a mutator the Forja does not turn on, should PIT run one
        ("    int n = 42;\n", "InlineConstantMutator", "Substituted 42 with 43"),
        ("    xs = new java.util.ArrayList<>();\n", "ConstructorCallMutator", "removed call"),
        # the call inside an expression: a value put in its place, and no statement taken out
        (
            "    int n = xs.size() + 1;\n",
            "NonVoidMethodCallMutator",
            "removed call to java/util/List::size",
        ),
        # a call the compiler wrote, which is not in the source
        (
            "    xs.add(a);\n",
            "NonVoidMethodCallMutator",
            "removed call to java/lang/Integer::valueOf",
        ),
    ],
)
def test_a_mutant_of_no_family_or_of_no_code_of_the_line_is_not_shown(
    body: str, operator: str, description: str
) -> None:
    assert alive(body, operator, description) == []


def test_two_places_on_one_line_show_the_statement_and_what_pit_says() -> None:
    """Nothing says which of the two comparisons PIT changed: the finding does not guess."""
    body = "    if (a > b && b >= 0) { a = b; }\n"
    source = HEAD + body + TAIL
    first, second = pit(FIRST, *BOUNDARY, index=3), pit(FIRST, *BOUNDARY, index=7)

    assert changes(source, first, second) == [
        "if (a > b && b >= 0) { a = b; } -> changed conditional boundary"
    ]


def test_a_condition_with_no_comparison_is_shown_by_its_statement() -> None:
    body = "    if (xs.isEmpty()) {\n      a = b;\n    }\n"

    assert alive(body, *NEGATE) == ["if (xs.isEmpty()) { ... -> negated conditional"]


def test_a_line_shows_one_mutant_and_a_file_seven() -> None:
    body = "".join(f"    boolean n{i} = a - {i} > b;\n" for i in range(PER_FILE + 2))
    source = HEAD + body + TAIL
    mutants = [
        pit(FIRST + i, operator, description)
        for i in range(PER_FILE + 2)
        for operator, description in (MATH, BOUNDARY)
    ]

    found = shown(mutants, source, "Calc.java", "seed", PIT)

    assert len(found) == PER_FILE
    assert len({site.line for site, _ in found}) == PER_FILE


# -- the arid nodes of Java ----------------------------------------------------------------------

SUM = ("MathMutator", "Replaced integer addition with subtraction")


@pytest.mark.parametrize(
    "body",
    [
        '    LOG.info("n " + (a + b));\n',
        '    log.warn("n {}", a + b);\n',
        '    this.logger.debug("n " + (a + b));\n',
        '    logger.warning("n " + (a + b));\n',
        "    System.out.println(a + b);\n",
        '    System.err.printf("%d", a + b);\n',
        "    Thread.sleep(a + b);\n",
        "    java.util.concurrent.TimeUnit.SECONDS.sleep(a + b);\n",
        "    TimeUnit.SECONDS.sleep(a + b);\n",
        # the text of an error, and how much room a collection starts with
        '    if (a > b) { throw new IllegalStateException("n " + (a + b)); }\n',
        "    java.util.List<Integer> ys = new java.util.ArrayList<>(a + b);\n",
        "    StringBuilder text = new StringBuilder(a + b);\n",
        "    assert a + b > 0;\n",
    ],
)
def test_no_finding_in_arid_code(body: str) -> None:
    assert alive(body, *SUM) == []


@pytest.mark.parametrize(
    "body",
    [
        "    ledger.log(a + b);\n",  # not a log by its name alone
        "    log.append(a + b);\n",  # the log of a ledger: what the code is for
        "    clock.sleep(a + b);\n",
        "    int n = xs.get(a + b);\n",
        "    xs = new java.util.LinkedList<>(java.util.List.of(a + b));\n",
        # a function written inside arid code is code of its own
        '    LOG.info(() -> "n " + (a + b));\n',
    ],
)
def test_what_only_looks_arid_is_shown(body: str) -> None:
    assert len(alive(body, *SUM)) == 1


def test_a_compound_statement_with_only_arid_code_is_arid_with_its_condition() -> None:
    quiet = '    if (a > b) {\n      LOG.info("big");\n    }\n'
    busy = '    if (a > b) {\n      LOG.info("big");\n      a = b;\n    }\n'

    assert alive(quiet, *NEGATE) == []
    assert alive(busy, *NEGATE) == ["a > b -> a <= b"]


def test_the_lookup_of_a_cache_is_arid() -> None:
    lookup = "    if (cache.containsKey(a)) {\n      return cache.get(a);\n    }\n"
    other = "    if (cache.containsKey(a)) {\n      return cache.get(b);\n    }\n"
    with_else = lookup.rstrip("\n") + " else {\n      a = b;\n    }\n"

    assert alive(lookup, *NEGATE) == []
    assert len(alive(other, *NEGATE)) == 1
    assert len(alive(with_else, *NEGATE)) == 1


@pytest.mark.parametrize("name", ["equals", "hashCode", "toString", "clone"])
def test_the_methods_of_object_that_are_usually_generated_are_arid(name: str) -> None:
    source = f"class Calc {{\n  public int {name}(int a, int b) {{\n    return a + b;\n  }}\n}}\n"

    assert changes(source, pit(3, *SUM)) == []


def test_the_configuration_of_a_guice_module_is_arid() -> None:
    body = "  protected void configure() {\n    install(other);\n  }\n}\n"
    mutant = pit(3, "VoidMethodCallMutator", "removed call to com/acme/M::install")

    assert changes("class M extends AbstractModule {\n" + body, mutant) == []
    assert changes("class M extends com.google.inject.PrivateModule {\n" + body, mutant) == []
    assert changes("class M extends Settings {\n" + body, mutant) == ["delete install(other);"]


def test_a_length_against_zero_is_never_made_always_true_or_never_true() -> None:
    for body in (
        "    if (xs.size() > 0) { a = b; }\n",
        "    if (text.length() > 0) { a = b; }\n",
        "    if (array.length > 0) { a = b; }\n",
        "    if (0 < xs.size()) { a = b; }\n",
    ):
        assert alive(body, *BOUNDARY) == [], body
    # the other change of the same comparison is one a test can notice
    assert alive("    if (xs.size() > 0) { a = b; }\n", *NEGATE) == [
        "xs.size() > 0 -> xs.size() <= 0"
    ]
    assert alive("    if (xs.size() > 1) { a = b; }\n", *BOUNDARY) == [
        "xs.size() > 1 -> xs.size() >= 1"
    ]


def test_the_place_is_looked_for_in_the_line_of_the_mutant_and_in_no_other() -> None:
    source = HEAD + "    int n = a - b;\n    int m = b - a;\n" + TAIL

    assert changes(source, pit(FIRST, *MATH)) == ["a - b -> a + b"]
    assert changes(source, pit(FIRST + 1, *MATH)) == ["b - a -> b + a"]


@pytest.mark.parametrize(
    ("body", "operator", "description", "change"),
    [
        # ``x++`` on a field is a sum in the compiled class
        ("    this.calls++;\n", *SUM, "this.calls++ -> Replaced integer addition with subtraction"),
        (
            "    a += 2;\n",
            "IncrementsMutator",
            "Changed increment from 2 to -2",
            "a += 2 -> Changed increment from 2 to -2",
        ),
        # of the two signs before a value, only the minus is a negation of a number
        (
            "    int n = g(!ok, -a);\n",
            "InvertNegsMutator",
            "removed negation",
            "-a -> removed negation",
        ),
    ],
)
def test_each_mutator_finds_its_own_code_in_the_line(
    body: str, operator: str, description: str, change: str
) -> None:
    assert alive(body, operator, description) == [change]


def test_the_statement_of_a_line_is_the_outermost_that_starts_on_it() -> None:
    body = "    int n = a;\n    if (ready) return b;\n"

    assert alive(body, *NEGATE, line=FIRST + 1) == ["if (ready) return b; -> negated conditional"]


@pytest.mark.parametrize(
    "inside",
    [
        '      for (int i = 0; i < a; i++) {\n        LOG.info("x");\n      }\n',
        '      while (a > 0) LOG.info("x");\n',
        '      try {\n        LOG.info("x");\n      } catch (RuntimeException e) {\n'
        '        LOG.warn("y");\n      } finally {\n        System.out.println(a);\n      }\n',
        '      switch (a) {\n        case 1:\n          LOG.info("x");\n          break;\n'
        "        default:\n          break;\n      }\n",
        '      synchronized (this) {\n        LOG.info("x");\n      }\n',
    ],
)
def test_every_compound_statement_with_only_arid_code_is_arid(inside: str) -> None:
    """Seen from the ``if`` around it, which is arid when all it holds is."""
    arid = "    if (a > b) {\n" + inside + "    }\n"
    busy = "    if (a > b) {\n" + inside.replace('LOG.info("x")', "a = b", 1) + "    }\n"

    assert alive(arid, *NEGATE) == []
    assert alive(busy, *NEGATE) == ["a > b -> a <= b"]


def test_an_if_that_only_returns_with_no_value_is_no_lookup_of_a_cache() -> None:
    body = "    if (cache.containsKey(a)) {\n      return;\n    }\n"

    assert len(alive(body, *NEGATE)) == 1


def test_only_a_length_against_zero_is_spared_the_change_of_its_boundary() -> None:
    assert alive("    if (it.next() > 0) { a = b; }\n", *BOUNDARY) == [
        "it.next() > 0 -> it.next() >= 0"
    ]
    assert alive("    if (this.count > 0) { a = b; }\n", *BOUNDARY) == [
        "this.count > 0 -> this.count >= 0"
    ]
    assert alive("    if (0 < a) { a = b; }\n", *BOUNDARY) == ["0 < a -> 0 <= a"]


def test_unreached_lines_are_those_of_a_mutant_no_test_killed_in_any_code_and_no_other_file() -> (
    None
):
    source = HEAD + "    int n = a - b;\n    log.info(a - b);\n" + TAIL
    uncovered = pit(FIRST, *MATH, status=MutantStatus.UNCOVERED)
    arid = pit(FIRST + 1, *MATH, status=MutantStatus.SURVIVED)
    elsewhere = dataclasses.replace(uncovered, file="Other.java")

    assert unreached([uncovered, arid, elsewhere], source, "Calc.java", PIT) == frozenset(
        {FIRST, FIRST + 1}
    )


@pytest.mark.parametrize("status", [MutantStatus.KILLED, MutantStatus.TIMEOUT])
def test_a_mutant_a_test_killed_is_no_unreached_line(status: MutantStatus) -> None:
    source = HEAD + "    int n = a - b;\n" + TAIL

    assert unreached([pit(FIRST, *MATH, status=status)], source, "Calc.java", PIT) == frozenset()
