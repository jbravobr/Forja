"""Arid nodes in Go: where a change says nothing about the tests, no site is left."""

import pytest

from forja.mutation.sites import discover, productive

HEAD = "package p\n\nvar cache map[int]int\n\nfunc f(a, b int, xs []int, key string) int {\n"
TAIL = "\treturn a\n}\n"


def kept(body: str) -> list[str]:
    """The changes of a token left: the statements taken out are in ``test_removal``."""
    found = productive(HEAD + body + TAIL, "p.go")
    return [site.description for site in found if site.family != "SBR"]


def every(body: str) -> list[str]:
    return [site.description for site in discover(HEAD + body + TAIL, "p.go")]


@pytest.mark.parametrize(
    "body",
    [
        '\tlog.Printf("%d", a+b)\n',
        '\tlogger.Info("sum", a+b)\n',
        '\ts.Logger.Debugf("%d", a-b)\n',
        '\tslog.Info("sum", "n", a*b)\n',
        "\tfmt.Println(a + b)\n",
        "\tprintln(a + b)\n",
        "\tdefer log.Print(a + b)\n",
        "\tgo log.Print(a + b)\n",
        '\tklog.Warningf("%d", a+b)\n',
        '\tlogger.Errorw("sum", "n", a+b)\n',
        "\ttime.Sleep(time.Duration(a + b))\n",
        "\truntime.KeepAlive(a + b)\n",
        '\tflag.IntVar(&n, "n", 1, "how many")\n',
    ],
)
def test_a_statement_no_unit_test_looks_at_holds_no_site(body: str) -> None:
    assert every(body) != []
    assert kept(body) == []


@pytest.mark.parametrize(
    ("body", "left"),
    [
        ("\ts := make([]int, a+2)\n\t_ = s\n", []),
        ('\tv := flag.Int("n", 1, "how many")\n\t_ = v\n', []),
        ("\td := time.Duration(a) * 2 * time.Second\n\t_ = d\n", []),
        ("\tc, stop := context.WithTimeout(parent, base*2)\n\t_, _ = c, stop\n", []),
        ("\tt := time.NewTimer(wait * 2)\n\t_ = t\n", []),
        ('\terr := fmt.Errorf("%d too many", a-b)\n\t_ = err\n', []),
        ('\terr := errors.New("no " + key)\n\t_ = err\n', []),
        # what is beside the arid expression in the same statement is still changed
        ("\tn := len(make([]int, a+2)) + b\n\t_ = n\n", ["+ -> -"]),
    ],
)
def test_an_arid_expression_holds_no_site_and_the_rest_of_its_statement_does(
    body: str, left: list[str]
) -> None:
    assert len(every(body)) > len(left)
    assert kept(body) == left


@pytest.mark.parametrize(
    "body",
    [
        "\tx := a + b\n\t_ = x\n",  # a declaration is not arid: only its removal would be
        "\tstore.Save(a + b)\n",
        '\ts := fmt.Sprintf("%d", a+b)\n\t_ = s\n',
        "\tfmt.Fprintln(w, a+b)\n",  # written where the caller said, not to the standard output
        "\tw := time.Duration(a) * 2\n\t_ = w\n",  # no unit of time: a number like any other
        "\tm := a * time.January\n\t_ = m\n",  # of the package of time, and no unit of it
        "\ts := a * unit.Second\n\t_ = s\n",  # a unit of something else
        "\t(log).Print(a + b)\n",  # not a name: nothing says it is a log
        "\tlog.With(key).Print(a + b)\n",
        # called ``log``, and what it does is no log line: the log of a ledger, say
        "\tlog.Append(a + b)\n",
        "\ts.log.Commit(a + b)\n",
        '\tlogger.Fatalf("%d", a+b)\n',
        # a method is not arid for its name: the type it belongs to is not known
        "\ttask.SetDeadline(base + a)\n",
        "\ttree.Grow(a * 2)\n",
        "\tclock.Sleep(a + b)\n",
    ],
)
def test_what_only_looks_like_an_arid_node_keeps_its_sites(body: str) -> None:
    assert kept(body) == every(body) != []


@pytest.mark.parametrize(
    "body",
    [
        '\tif a > b {\n\t\tlog.Println("big", a-b)\n\t}\n',
        "\tif a > b {\n\t}\n",  # nothing in it: no test tells the condition from its opposite
        '\tif a > b {\n\t\t// say it\n\t\tlog.Print("big")\n\t}\n',
        '\tif a > b {\n\t\tlog.Print("big")\n\t} else if a < b {\n\t\tfmt.Println("small")\n\t}\n',
        '\tif a > b {\n\t\tlog.Print("big")\n\t} else {\n\t\tlog.Print("small")\n\t}\n',
        "\tfor i := 0; i < a; i++ {\n\t\ttime.Sleep(10 * time.Millisecond)\n\t}\n",
        '\tswitch {\n\tcase a > b:\n\t\tlog.Print("x")\n\tdefault:\n\t\tlog.Print("y")\n\t}\n',
        '\tif a > b {\n\t\tif a > 1 {\n\t\t\tlog.Print("x")\n\t\t}\n\t}\n',
        '\tif a > b {\n\t\t{\n\t\t\tlog.Print("x")\n\t\t}\n\t}\n',
    ],
)
def test_a_compound_node_with_only_arid_bodies_is_arid_with_its_condition(body: str) -> None:
    assert every(body) != []
    assert kept(body) == []


@pytest.mark.parametrize(
    ("body", "left"),
    [
        (
            '\tif a > b {\n\t\tlog.Println("big")\n\t} else {\n\t\treturn a - b\n\t}\n',
            ["> -> >=", "- -> +"],
        ),
        # a log line that ends the program is more than a log line
        ('\tif a > b {\n\t\tlog.Fatal("big")\n\t}\n', ["> -> >="]),
        # the text of the panic is not changed; the condition that leads to it is
        ('\tif a > b {\n\t\tpanic("bad " + key)\n\t}\n', ["> -> >="]),
        # a case is a compound node too: the one that only logs is arid with its condition, and
        # the switch is not, for the other case does something
        (
            '\tswitch {\n\tcase a > b:\n\t\tlog.Print("x")\n\tdefault:\n\t\treturn a + b\n\t}\n',
            ["+ -> -"],
        ),
        (
            "\tswitch {\n\tcase a > b:\n\t\tb++\n\tdefault:\n\t\treturn a + b\n\t}\n",
            ["> -> >=", "+ -> -"],
        ),
        ('\tfor i := 0; i < a; i++ {\n\t\tlog.Print("x")\n\t\tb++\n\t}\n', ["0 -> 1", "< -> <="]),
        # an ``else if`` that does something keeps the whole chain
        (
            '\tif a > b {\n\t\tlog.Print("big")\n\t} else if a < b {\n\t\treturn b\n\t}\n',
            ["> -> >=", "< -> <="],
        ),
        (
            '\tif a > b {\n\t\tlog.Print("big")\n\t} else {\n\t\tb++\n\t}\n',
            ["> -> >="],
        ),
        ("\tif a > b {\n\t\treturn b\n\t}\n", ["> -> >="]),
    ],
)
def test_one_statement_that_is_not_arid_keeps_the_compound_node_and_its_condition(
    body: str, left: list[str]
) -> None:
    assert kept(body) == left


@pytest.mark.parametrize(
    ("body", "left"),
    [
        # the function handed to the log line is code of its own
        ("\tlog.Print(func() int {\n\t\treturn a + b\n\t}())\n", ["+ -> -"]),
        ("\tdefer log.Print(func() int {\n\t\treturn a + b\n\t}())\n", ["+ -> -"]),
        ("\ts := make([]int, func() int {\n\t\treturn a * b\n\t}())\n\t_ = s\n", ["* -> /"]),
        # the ``if`` that only logs is still arid with its condition; the function is not
        (
            "\tif a > b {\n\t\tlog.Print(func() int {\n\t\t\treturn a - b\n\t\t}())\n\t}\n",
            ["- -> +"],
        ),
        # and inside the function the rules hold again
        ("\tlog.Print(func() int {\n\t\tlog.Print(a + b)\n\t\treturn a - b\n\t}())\n", ["- -> +"]),
    ],
)
def test_a_function_written_inside_arid_code_is_not_arid_for_that(
    body: str, left: list[str]
) -> None:
    assert kept(body) == left


def test_the_lookup_of_a_cache_is_arid_and_an_if_of_the_same_shape_that_returns_other_is_not() -> (
    None
):
    lookup = "\tif v, ok := cache[a+1]; ok {\n\t\treturn v\n\t}\n"
    other_value = "\tif v, ok := cache[a+1]; ok {\n\t\treturn b\n\t}\n"
    with_else = "\tif v, ok := cache[a+1]; ok {\n\t\treturn v\n\t} else {\n\t\tb++\n\t}\n"
    other_condition = "\tif v, ok := cache[a+1]; v > 1 {\n\t\treturn v\n\t}\n"

    assert every(lookup) == ["+ -> -", "1 -> 0"]
    assert kept(lookup) == []
    assert kept(other_value) == ["+ -> -", "1 -> 0"]
    assert kept(with_else) == ["+ -> -", "1 -> 0"]
    assert kept(other_condition) == ["+ -> -", "1 -> 0", "> -> >=", "1 -> 0"]


@pytest.mark.parametrize(
    "body",
    [
        # one name only, though what it reads is a map and what it returns is the name
        "\tif v := cache[a+1]; v > 1 {\n\t\treturn v\n\t}\n",
        # two names and the right condition, read from a call and not from a map
        "\tif v, ok := lookup(a + 1); ok {\n\t\treturn v\n\t}\n",
        # the value found is kept, not returned
        "\tif v, ok := cache[a+1]; ok {\n\t\tb = v\n\t}\n",
        # more is done than returning it
        "\tif v, ok := cache[a+1]; ok {\n\t\tb++\n\t\treturn v\n\t}\n",
        # what is returned is made of the value, and is not the value
        "\tif v, ok := cache[a+1]; ok {\n\t\treturn v + b\n\t}\n",
    ],
)
def test_an_if_that_only_resembles_the_lookup_of_a_cache_keeps_its_sites(body: str) -> None:
    assert kept(body) == every(body) != []


def test_a_lookup_that_returns_the_value_with_others_is_still_one() -> None:
    assert kept("\tif v, ok := cache[a+1]; ok {\n\t\treturn v, nil\n\t}\n") == []


@pytest.mark.parametrize(
    ("condition", "left"),
    [
        # never changed into a comparison that is always true or never true
        ("len(xs) > 0", ["0 -> 1"]),
        ("len(xs) <= 0", ["0 -> 1"]),
        ("0 < len(xs)", ["0 -> 1"]),
        ("0 >= len(xs)", ["0 -> 1"]),
        # the other changes of a length compared with zero are made
        ("len(xs) == 0", ["== -> !=", "0 -> 1"]),
        ("len(xs) != 0", ["!= -> ==", "0 -> 1"]),
        ("len(xs) >= 1", [">= -> >", "1 -> 0"]),
        ("len(xs) > a", ["> -> >="]),
        ("a > 0", ["> -> >=", "0 -> 1"]),
        ("0 < a", ["0 -> 1", "< -> <="]),
        ("a >= len(xs)", [">= -> >"]),
        ("size(xs) > 0", ["> -> >=", "0 -> 1"]),
        ('len(xs) > len("0")', ["> -> >="]),
    ],
)
def test_a_length_compared_with_zero_is_not_changed_into_what_cannot_be(
    condition: str, left: list[str]
) -> None:
    assert kept(f"\tif {condition} {{\n\t\treturn b\n\t}}\n") == left


def test_the_arid_rules_of_go_leave_the_logging_call_out() -> None:
    source = "package p\n\nfunc f(a, b int) int {\n\tlog.Print(a + b)\n\treturn a - b\n}\n"

    assert [site.description for site in discover(source, "p.go")] == ["+ -> -", "- -> +"]
    assert [site.description for site in productive(source, "p.go")] == ["- -> +"]


def test_a_file_that_does_not_parse_is_refused_as_by_discover() -> None:
    with pytest.raises(SyntaxError):
        productive("package p\n\nfunc (\n", "p.go")
    with pytest.raises(ValueError, match="no grammar"):
        productive("x", "notes.txt")
