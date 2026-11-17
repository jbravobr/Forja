import pytest

from forja.mutation import Site, apply_site
from forja.mutation.sites import discover, productive


def sites_of(body: str, header: str = "func f(a, b int, c bool) int {") -> list[Site]:
    indented = "".join(f"\t{line}\n" for line in body.strip().splitlines())
    return discover(f"package p\n\n{header}\n{indented}}}\n", "p.go")


def changes(body: str) -> list[str]:
    return [site.description for site in sites_of(body)]


@pytest.mark.parametrize(
    ("body", "expected"),
    [
        ("return a + b", ["+ -> -"]),
        ("return a - b", ["- -> +"]),
        ("return a * b", ["* -> /"]),
        ("return a < b", ["< -> <="]),
        ("return a <= b", ["<= -> <"]),
        ("return a > b", ["> -> >="]),
        ("return a >= b", [">= -> >"]),
        ("return a == b", ["== -> !="]),
        ("return a != b", ["!= -> =="]),
        ("return a && c", ["&& -> ||"]),
        ("return a || c", ["|| -> &&"]),
        ("return !c", ["delete !"]),
        ("return -a", ["delete -"]),
        ("return true", ["true -> false"]),
        ("return false", ["false -> true"]),
        ("return 0", ["0 -> 1"]),
        ("return 1", ["1 -> 0"]),
    ],
)
def test_each_operator_has_one_change_worded_as_the_mutator_words_it(
    body: str, expected: list[str]
) -> None:
    assert changes(body) == expected


@pytest.mark.parametrize(
    "body",
    [
        "return a / b",
        "return a % b",
        "return a & b",
        "return a | b",
        "return a ^ b",
        "return a << b",
        "return +a",
        "return ^a",
        "return 2",
        "return 1.0",
        "return 0x1",
        "return 1_0",
        "return 00",
        "return nil",
        'return "a + b && true 1"',
        "return `a + b && true 1`",
        "return a // + - && !1",
        "a += b",
        "a -= 2",
    ],
)
def test_what_the_mutator_does_not_change_is_not_a_site(body: str) -> None:
    assert changes(body) == []


def test_code_outside_a_function_has_no_site() -> None:
    source = "package p\n\nvar Flag = true\n\nfunc (c C) m() int {\n\treturn 0\n}\n"
    assert [(s.line, s.function) for s in discover(source, "p.go")] == [(6, "m")]


def test_a_closure_belongs_to_the_function_that_holds_it() -> None:
    source = "package p\n\nfunc f(a int) int {\n\tg := func() int { return a + 1 }\n\treturn 0\n}\n"
    assert [(s.line, s.function, s.description) for s in discover(source, "p.go")] == [
        (4, "f", "+ -> -"),
        (4, "f", "1 -> 0"),
        (5, "f", "0 -> 1"),
    ]


def test_a_negative_one_has_two_sites() -> None:
    assert changes("return -1") == ["delete -", "1 -> 0"]


def test_every_operator_of_a_chain_is_a_site() -> None:
    assert changes("return a < b <= 2") == ["< -> <=", "<= -> <"]
    assert changes("return a && c || c") == ["&& -> ||", "|| -> &&"]
    assert changes("return a && c && c") == ["&& -> ||", "&& -> ||"]


def test_a_binary_minus_before_a_unary_one_is_two_different_sites() -> None:
    assert changes("return a - -b") == ["- -> +", "delete -"]


def test_the_operators_of_a_parenthesised_expression_keep_their_order() -> None:
    assert changes("return (a + b) * 2") == ["+ -> -", "* -> /"]


def test_offsets_are_bytes_of_utf_8_and_lines_are_one_based() -> None:
    source = 'package p\n\nfunc f(a, b int) int {\n\tx := "ção"; return a + b\n}\n'
    (site,) = discover(source, "p.go")
    assert site.line == 4
    assert source.encode()[site.start : site.end] == b"+"
    assert apply_site(source, site) == (
        'package p\n\nfunc f(a, b int) int {\n\tx := "ção"; return a - b\n}\n'
    )


def test_a_site_knows_the_line_its_statement_starts_on() -> None:
    source = (
        "package p\n"
        "\n"
        "func f(a, b int) int {\n"
        "\tif a >\n"
        "\t\t0 {\n"
        "\t\treturn 1\n"
        "\t}\n"
        "\treturn a -\n"
        "\t\tb\n"
        "}\n"
    )

    found = [(s.description, s.line, s.anchor_line, s.lines) for s in discover(source, "p.go")]

    assert found == [
        ("> -> >=", 4, 4, (4,)),
        ("0 -> 1", 5, 4, (5, 4)),
        ("1 -> 0", 6, 6, (6,)),
        ("- -> +", 8, 8, (8,)),
    ]


def test_a_site_built_without_a_statement_line_is_anchored_on_its_own() -> None:
    site = Site(
        line=7, start=0, end=1, original="+", mutant="-", category="arithmetic", function="f"
    )

    assert site.anchor_line == 7
    assert site.lines == (7,)


def test_sites_come_in_file_order() -> None:
    sites = sites_of("if a > 0 {\n\treturn b + 1\n}\nreturn 1")
    assert [(s.line, s.start) for s in sites] == sorted((s.line, s.start) for s in sites)
    assert [s.description for s in sites] == ["> -> >=", "0 -> 1", "+ -> -", "1 -> 0", "1 -> 0"]


def test_a_method_is_named_by_its_bare_name() -> None:
    source = "package p\n\ntype C struct{}\n\nfunc (c C) Method() int {\n\treturn 0\n}\n"
    assert [(s.line, s.function) for s in discover(source, "p.go")] == [(6, "Method")]


def test_source_that_is_not_go_raises_syntax_error() -> None:
    with pytest.raises(SyntaxError):
        discover("package p\n\nfunc f(:\n", "p.go")


@pytest.mark.parametrize(
    ("path", "source"),
    [
        ("m.py", "def f(a, b):\n    return a + b\n"),
        ("A.java", "class A { int f(int a) { return a + 1; } }"),
        ("a.ts", "function f(a) { return a + 1; }"),
        ("a.js", "function f(a) { return a + 1; }"),
        ("A.cs", "class A { int F(int a) { return a + 1; } }"),
    ],
)
def test_a_file_that_is_not_go_is_refused_by_discover_and_productive(
    path: str, source: str
) -> None:
    with pytest.raises(ValueError):
        discover(source, path)
    with pytest.raises(ValueError):
        productive(source, path)


def test_apply_refuses_a_site_that_does_not_belong_to_the_source() -> None:
    (site,) = sites_of("return a + b")
    with pytest.raises(ValueError, match="no longer has"):
        apply_site("package p\n\nfunc f(a, b int) int {\n\treturn a * b\n}\n", site)


def test_go_changes_a_star_into_a_slash_and_never_a_slash() -> None:
    source = """package p

func f(a, b int) int {
	return a * b + a / b
}
"""
    assert [site.description for site in discover(source, "p.go")] == ["* -> /", "+ -> -"]
