"""The mutants Stryker.NET ran, judged by the method: the family of each change it names, and the
arid nodes of C#, where a mutant that lives is no finding."""

import pytest

from forja.core.reports import MutantStatus, ReportFormat
from forja.mutation.tool import shown
from tests.mutation.test_tool import at

ELEMENTS = ReportFormat.MUTATION_ELEMENTS_JSON
PATH = "Calc.cs"
HEAD = (
    "namespace Calc;\n\npublic class Calculator\n{\n"
    "    public int F(int a, int b, List<int> xs, string key)\n    {\n"
)
TAIL = "        return a;\n    }\n}\n"
ARITHMETIC = "Arithmetic mutation"
STATEMENT = "Statement mutation"
BLOCK = "Block removal mutation"
EQUALITY = "Equality mutation"


def changes(source: str, *mutants: object) -> list[str]:
    found = shown(mutants, source, PATH, "seed", ELEMENTS)  # type: ignore[arg-type]
    return [site.description for site, _ in found]


def alive(body: str, target: str, operator: str = ARITHMETIC, replacement: str = "x") -> list[str]:
    """What is shown of one mutant that lives in ``target``, inside the body of a method."""
    source = HEAD + body + TAIL
    return changes(source, at(source, target, operator, replacement, path=PATH))


def in_class(members: str, target: str, operator: str = ARITHMETIC) -> list[str]:
    """The same, for a mutant in ``target`` among the members of a class."""
    source = "namespace Calc;\n\npublic class Thing : Base\n{\n" + members + "}\n"
    return changes(source, at(source, target, operator, "x", path=PATH))


# -- the family of each change ---------------------------------------------------------------------


@pytest.mark.parametrize(
    ("body", "target", "operator", "replacement", "family", "change"),
    [
        ("        var n = a * b;\n", "a * b", ARITHMETIC, "a / b", "AOR", "a * b -> a / b"),
        ("        var n = a & b;\n", "a & b", "Bitwise mutation", "a | b", "AOR", "a & b -> a | b"),
        (
            "        a += b;\n",
            "a += b",
            "AddAssignmentExpression to SubtractAssignmentExpression mutation",
            "a -= b",
            "AOR",
            "a += b -> a -= b",
        ),
        (
            '        key ??= "k";\n',
            'key ??= "k"',
            "CoalesceAssignmentExpression to SimpleAssignmentExpression mutation",
            'key = "k"',
            "LCR",
            'key ??= "k" -> key = "k"',
        ),
        ("        var n = a < b;\n", "a < b", EQUALITY, "a <= b", "ROR", "a < b -> a <= b"),
        (
            "        var n = a < b ? a : b;\n",
            "a < b ? a : b",
            "Conditional (true) mutation",
            "true ? a : b",
            "ROR",
            "a < b ? a : b -> true ? a : b",
        ),
        (
            "        var n = a < b ? a : b;\n",
            "a < b ? a : b",
            "Conditional (false) mutation",
            "false ? a : b",
            "ROR",
            "a < b ? a : b -> false ? a : b",
        ),
        (
            "        var n = a > 0 && b > 0;\n",
            "a > 0 && b > 0",
            "Logical mutation",
            "a > 0 || b > 0",
            "LCR",
            "a > 0 && b > 0 -> a > 0 || b > 0",
        ),
        (
            '        var n = key ?? "k";\n',
            'key ?? "k"',
            "Null coalescing mutation (remove right)",
            "key",
            "LCR",
            'key ?? "k" -> key',
        ),
        (
            '        var n = key ?? "k";\n',
            'key ?? "k"',
            "Null coalescing mutation (remove left)",
            '"k"',
            "LCR",
            'key ?? "k" -> "k"',
        ),
        (
            '        var n = key ?? "k";\n',
            'key ?? "k"',
            "Null coalescing mutation (left to right)",
            '"k" ?? key',
            "LCR",
            'key ?? "k" -> "k" ?? key',
        ),
        ("        var n = true;\n", "true", "Boolean mutation", "false", "UOI", "true -> false"),
        (
            "        if (xs.Contains(a)) { a = b; }\n",
            "xs.Contains(a)",
            "Negate expression",
            "!(xs.Contains(a))",
            "UOI",
            "xs.Contains(a) -> !(xs.Contains(a))",
        ),
        (
            "        var n = !xs.Contains(a);\n",
            "!xs.Contains(a)",
            "LogicalNotExpression to un-LogicalNotExpression mutation",
            "xs.Contains(a)",
            "UOI",
            "!xs.Contains(a) -> xs.Contains(a)",
        ),
        (
            "        var n = -a;\n",
            "-a",
            "UnaryMinusExpression to UnaryPlusExpression mutation",
            "+a",
            "UOI",
            "-a -> +a",
        ),
        (
            "        var n = ~a;\n",
            "~a",
            "BitwiseNotExpression to un-BitwiseNotExpression mutation",
            "a",
            "UOI",
            "~a -> a",
        ),
        (
            "        a++;\n",
            "a++",
            "PostIncrementExpression to PostDecrementExpression mutation",
            "a--",
            "UOI",
            "a++ -> a--",
        ),
        (
            "        --a;\n",
            "--a",
            "PreDecrementExpression to PreIncrementExpression mutation",
            "++a",
            "UOI",
            "--a -> ++a",
        ),
        ("        xs.Add(a);\n", "xs.Add(a);", STATEMENT, ";", "SBR", "delete xs.Add(a);"),
        ("        a++;\n", "a++;", STATEMENT, ";", "SBR", "delete a++;"),
        (
            "        if (a > b) { a = b; }\n",
            "{ a = b; }",
            BLOCK,
            "{}",
            "SBR",
            "empty the block",
        ),
    ],
)
def test_each_change_of_stryker_net_is_of_a_family_of_the_method(
    body: str, target: str, operator: str, replacement: str, family: str, change: str
) -> None:
    source = HEAD + body + TAIL
    mutant = at(source, target, operator, replacement, path=PATH)

    ((site, status),) = shown([mutant], source, PATH, "s", ELEMENTS)

    assert (site.family, site.description) == (family, change)
    assert status is MutantStatus.SURVIVED


@pytest.mark.parametrize(
    "operator",
    [
        "String mutation",
        "Array initializer mutation",
        "Collection initializer mutation",
        "Object initializer mutation",
        "Collection expression mutation",
        "Remove checked expression",
        "Linq method mutation (First() to FirstOrDefault())",
        "String Method Mutation (Replace Trim() with Empty String)",
        "Math method mutation (Floor() to Ceiling())",
        "Regex anchor removal mutation",
        "CastExpression to ParenthesizedExpression mutation",
        "SomethingNew mutation",
    ],
)
def test_a_change_of_no_family_of_the_method_is_not_looked_at(operator: str) -> None:
    assert alive("        var n = a - b;\n", "a - b", operator) == []


def test_a_mutant_no_test_reaches_lives_too() -> None:
    source = HEAD + "        var n = a - b;\n" + TAIL
    mutant = at(source, "a - b", ARITHMETIC, "a + b", MutantStatus.UNCOVERED, PATH)

    ((site, status),) = shown([mutant], source, PATH, "seed", ELEMENTS)

    assert (site.line, site.description) == (7, "a - b -> a + b")
    assert status is MutantStatus.UNCOVERED


# -- arid nodes ------------------------------------------------------------------------------------


@pytest.mark.parametrize(
    "body",
    [
        '        Console.WriteLine("sum " + (a - b));\n',
        "        Console.Error.Write(a - b);\n",
        "        Console.Out.WriteLine(a - b);\n",
        '        _logger.LogInformation("sum {Sum}", a - b);\n',
        "        this.logger.Info(a - b);\n",
        '        Log.Warning("sum {Sum}", a - b);\n',
        "        log.Debug(a - b);\n",
        "        Logger.Fatal(a - b);\n",
        '        _logger?.LogInformation("sum {Sum}", a - b);\n',
        "        this._logger?.LogDebug(a - b);\n",
        "        _logger!.LogError(a - b);\n",
        "        Debug.Assert(a - b > 0);\n",
        "        Trace.WriteLine(a - b);\n",
        "        Thread.Sleep(a - b);\n",
        "        await Task.Delay(a - b);\n",
    ],
)
def test_a_statement_no_unit_test_looks_at_holds_no_finding(body: str) -> None:
    assert alive(body, "a - b") == []
    statement = body.strip()
    assert alive(body, statement, STATEMENT, ";") == []


@pytest.mark.parametrize(
    "body",
    [
        "        ledger.Log(a - b);\n",  # a method named as a log, of something else
        "        log.Append(a - b);\n",  # something named as a log, doing something else
        "        Console.SetCursorPosition(a - b, 0);\n",
        "        clock.Sleep(a - b);\n",
        "        Task.Run(() => a - b);\n",
        "        xs.Add(a - b);\n",
        "        loggerFactory.LogInformation(a - b);\n",  # a name that only starts as a log
        "        ledger?.Log(a - b);\n",
        "        store?.Save(a - b);\n",
    ],
)
def test_a_statement_like_any_other_keeps_its_finding(body: str) -> None:
    assert alive(body, "a - b", replacement="a + b") == ["a - b -> a + b"]


def test_a_function_written_inside_arid_code_is_not_arid_for_that() -> None:
    body = "        _logger.LogDebug(xs.Select(x => x - b));\n"

    assert alive(body, "x - b", replacement="x + b") == ["x - b -> x + b"]


@pytest.mark.parametrize(
    "body",
    [
        '        throw new ArgumentException("out: " + (a - b));\n',
        '        var e = new System.InvalidOperationException($"out {a - b}");\n',
        "        var seen = new List<int>(a - b);\n",
        "        var seen = new Dictionary<string, int>(a - b);\n",
        "        var text = new System.Text.StringBuilder(a - b);\n",
    ],
)
def test_the_text_of_an_error_and_the_room_of_a_collection_hold_no_finding(body: str) -> None:
    assert alive(body, "a - b") == []


def test_the_error_itself_taken_out_is_a_finding() -> None:
    body = '        if (a > b) { throw new ArgumentException("out"); }\n'

    found = alive(body, 'throw new ArgumentException("out");', STATEMENT, ";")

    assert found == ['delete throw new ArgumentException("out");']


def test_anything_else_made_with_new_keeps_its_finding() -> None:
    assert alive("        var p = new Point(a - b, 0);\n", "a - b", replacement="a + b") == [
        "a - b -> a + b"
    ]


@pytest.mark.parametrize(
    "members",
    [
        "    public override bool Equals(object o)\n    {\n        return a - b == 0;\n    }\n",
        "    public override int GetHashCode()\n    {\n        return a - b;\n    }\n",
        '    public override string ToString()\n    {\n        return "" + (a - b);\n    }\n',
        # the module of Autofac and the one of Ninject: what a module of Guice is in Java
        "    protected override void Load(ContainerBuilder builder)\n    {\n"
        "        builder.Register(a - b);\n    }\n",
    ],
)
def test_a_method_that_is_usually_generated_and_the_load_of_a_module_hold_no_finding(
    members: str,
) -> None:
    source = "namespace Calc;\n\npublic class Thing : Module\n{\n" + members + "}\n"

    assert changes(source, at(source, "a - b", ARITHMETIC, "x", path=PATH)) == []


def test_a_method_named_load_in_a_class_that_is_no_module_keeps_its_finding() -> None:
    members = "    protected void Load(int a, int b)\n    {\n        total = a - b;\n    }\n"

    assert in_class(members, "a - b") == ["a - b -> x"]


@pytest.mark.parametrize(
    "lookup",
    [
        "        if (cache.TryGetValue(key, out var found)) { return found; }\n",
        "        if (cache.TryGetValue(key, out int found))\n            return found;\n",
        "        if (cache.TryGetValue(key, out found)) { return found; }\n",
        "        if (this.cache.ContainsKey(key)) { return this.cache[key]; }\n",
        "        if (cache.ContainsKey(key)) return cache[key];\n",
    ],
)
def test_the_lookup_of_a_cache_holds_no_finding(lookup: str) -> None:
    condition = lookup.partition("if (")[2].partition(")) ")[0].partition("))\n")[0] + ")"

    assert alive(lookup, condition, "Negate expression", "!x") == []


@pytest.mark.parametrize(
    "body",
    [
        "        if (cache.TryGetValue(key, out var found)) { return a; }\n",
        "        if (cache.TryGetValue(key, out var found)) { hits++; return found; }\n",
        "        if (cache.TryGetValue(key, out var found)) { return found; } else { a++; }\n",
        "        if (cache.ContainsKey(key)) { hits++; return cache[key]; }\n",
        "        if (TryGetValue(key, out var found)) { return found; }\n",
        "        if (cache.ContainsKey(key)) { return other[key]; }\n",
        "        if (cache.ContainsKey(key)) { return cache[a]; }\n",
        "        if (cache.Contains(key)) { return cache[key]; }\n",
        "        if (ContainsKey(key)) { return cache[key]; }\n",
    ],
)
def test_an_if_that_only_looks_like_the_lookup_of_a_cache_keeps_its_finding(body: str) -> None:
    condition = body.partition("if (")[2].partition(")) ")[0] + ")"

    assert alive(body, condition, "Negate expression", "!x") == [f"{condition} -> !x"]


@pytest.mark.parametrize(
    "body",
    [
        "        if (a > b) { Console.WriteLine(a); }\n",
        "        if (a > b) Console.WriteLine(a);\n",
        "        if (a > b) { Console.WriteLine(a); } else { _logger.LogDebug(b); }\n",
        "        if (a > b) { }\n",
        "        while (a > b) { Thread.Sleep(1); }\n",
        "        do { Thread.Sleep(1); } while (a > b);\n",
        "        for (var i = 0; a > b; i++) { Console.Write(i); }\n",
        "        foreach (var x in xs) { if (a > b) { Console.Write(x); } }\n",
        "        try { a++; } catch (Exception e) when (a > b) { Console.Write(e); }\n",
        "        try { Console.Write(a); } finally { if (a > b) { Console.Write(b); } }\n",
        "        if (a > b) { try { Console.Write(a); } finally { Console.Write(b); } }\n",
        "        lock (Pick(a > b)) { Console.Write(a); }\n",
        "        using (var d = Open(a > b)) { Console.Write(a); }\n",
        "        switch (a > b) { case true: Console.Write(a); break; default: break; }\n",
    ],
)
def test_a_compound_statement_with_only_arid_bodies_holds_no_finding(body: str) -> None:
    assert alive(body, "a > b", EQUALITY, "a >= b") == []


@pytest.mark.parametrize(
    "body",
    [
        "        if (a > b) { Console.WriteLine(a); a++; }\n",
        "        if (a > b) { Console.WriteLine(a); } else { a++; }\n",
        "        while (a > b) { a--; }\n",
        "        try { Console.Write(a); } catch (Exception e) when (a > b) { a++; }\n",
        "        if (a > b) { try { Console.Write(a); } finally { a++; } }\n",
        "        lock (Pick(a > b)) { a++; }\n",
        "        using (var d = Open(a > b)) { a++; }\n",
        "        switch (a > b) { case true: a++; break; default: break; }\n",
        "        switch (a > b) { case true: Console.Write(a); break; default: a++; break; }\n",
    ],
)
def test_a_compound_statement_that_does_something_keeps_its_finding(body: str) -> None:
    assert alive(body, "a > b", EQUALITY, "a >= b") == ["a > b -> a >= b"]


@pytest.mark.parametrize(
    ("comparison", "replacement"),
    [
        ("xs.Count > 0", "xs.Count >= 0"),
        ("xs.Count > 0", "xs.Count < 0"),
        ("key.Length > 0", "key.Length >= 0"),
        ("xs.Count() > 0", "xs.Count() < 0"),
        ("0 < xs.Count", "0 <= xs.Count"),
        ("0 < xs.Count", "0 > xs.Count"),
    ],
)
def test_a_length_against_zero_is_not_shown_as_always_or_never_true(
    comparison: str, replacement: str
) -> None:
    body = f"        if ({comparison}) {{ a = b; }}\n"

    assert alive(body, comparison, EQUALITY, replacement) == []


@pytest.mark.parametrize(
    ("comparison", "replacement"),
    [
        ("xs.Count > 1", "xs.Count >= 1"),
        ("xs.Count == 0", "xs.Count != 0"),
        ("xs.Capacity > 0", "xs.Capacity >= 0"),
        ("a > 0", "a >= 0"),
        ("0 < a", "0 <= a"),
        ("a < xs.Count", "a <= xs.Count"),
        ("xs.Count > a", "xs.Count >= a"),
    ],
)
def test_any_other_comparison_keeps_its_finding(comparison: str, replacement: str) -> None:
    body = f"        if ({comparison}) {{ a = b; }}\n"

    assert alive(body, comparison, EQUALITY, replacement) == [f"{comparison} -> {replacement}"]


@pytest.mark.parametrize(
    ("members", "block"),
    [
        ("    public void M()\n    {\n        total++;\n    }\n", "{\n        total++;\n    }"),
        ("    public Thing()\n    {\n        total = 1;\n    }\n", "{\n        total = 1;\n    }"),
        ("    public int P { get { return total; } }\n", "{ return total; }"),
        (
            "    public void M()\n    {\n        void Local() { total++; }\n        Local();\n"
            "    }\n",
            "{ total++; }",
        ),
        (
            "    public void M()\n    {\n        Run(() => { total++; });\n    }\n",
            "{ total++; }",
        ),
        (
            "    public void M()\n    {\n        Run(delegate { total++; });\n    }\n",
            "{ total++; }",
        ),
    ],
)
def test_the_body_of_a_function_emptied_is_no_finding(members: str, block: str) -> None:
    assert in_class(members, block, BLOCK) == []


def test_a_block_inside_a_function_emptied_is_a_finding() -> None:
    members = "    public void M(int a)\n    {\n        if (a > 0) { total++; }\n    }\n"

    assert in_class(members, "{ total++; }", BLOCK) == ["empty the block"]
