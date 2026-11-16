"""Statement block removal in Go: what is taken out, and what is left for the compiler or for
being arid."""

import pytest

from forja.mutation.apply import apply_site
from forja.mutation.model import Site
from forja.mutation.sites import discover, productive

HEAD = "package p\n\nfunc f(a, b int, xs []int, ch chan int) int {\n"
TAIL = "\treturn a\n}\n"
IF = "delete if a > b { ..."
EMPTY = "empty the block"


def sites(source: str) -> list[Site]:
    return [site for site in productive(source, "p.go") if site.family == "SBR"]


def removed(body: str) -> list[str]:
    return [site.description for site in sites(HEAD + body + TAIL)]


def of(source: str) -> list[str]:
    return [site.description for site in sites(source)]


@pytest.mark.parametrize(
    ("body", "taken_out"),
    [
        ("\tstore.Save(a)\n", ["delete store.Save(a)"]),
        ("\tb++\n", ["delete b++"]),
        ("\tb--\n", ["delete b--"]),
        ("\tb = a\n", ["delete b = a"]),
        ("\tb += a\n", ["delete b += a"]),
        ("\tch <- a\n", ["delete ch <- a"]),
        ("\t<-ch\n", ["delete <-ch"]),
        ("\tgo work(a)\n", ["delete go work(a)"]),
        ("\tdefer done()\n", ["delete defer done()"]),
        ("\tif a > b {\n\t\tb++\n\t}\n", [IF, EMPTY, "delete b++"]),
        (
            "\tif a > b {\n\t\tb++\n\t} else {\n\t\tb--\n\t}\n",
            [IF, EMPTY, "delete b++", EMPTY, "delete b--"],
        ),
        (
            "\tif a > b {\n\t\tb++\n\t} else if a < b {\n\t\tb--\n\t}\n",
            [IF, EMPTY, "delete b++", EMPTY, "delete b--"],
        ),
        ("\tfor a < b {\n\t\ta++\n\t}\n", ["delete for a < b { ...", EMPTY, "delete a++"]),
        ("\tswitch a {\n\tcase 1:\n\t\tb++\n\t}\n", ["delete switch a { ...", "delete b++"]),
        (
            "\tselect {\n\tcase <-ch:\n\t\tb++\n\tdefault:\n\t}\n",
            ["delete select { ...", "delete b++"],
        ),
        ("\t{\n\t\tb++\n\t}\n", [EMPTY, "delete b++"]),
        (
            "\tfor a < b {\n\t\ta++\n\t\tif a == 3 {\n\t\t\tbreak\n\t\t}\n\t\tcontinue\n\t}\n",
            [
                "delete for a < b { ...",
                EMPTY,
                "delete a++",
                "delete if a == 3 { ...",
                EMPTY,
                "delete break",
                "delete continue",
            ],
        ),
        (
            "\tswitch a {\n\tcase 1:\n\t\tb++\n\t\tfallthrough\n\tdefault:\n\t\tb--\n\t}\n",
            ["delete switch a { ...", "delete b++", "delete fallthrough", "delete b--"],
        ),
    ],
)
def test_a_statement_is_taken_out_whole_and_a_block_is_emptied(
    body: str, taken_out: list[str]
) -> None:
    assert removed(body) == taken_out


@pytest.mark.parametrize(
    "body",
    [
        "\treturn b\n",
        "\tvar x int\n\tx++\n\tx++\n",
        "\tx := b\n\tx++\n\tx++\n",
        "\tconst k = 3\n",
        "\ttype pair struct{ a, b int }\n",
    ],
)
def test_a_return_and_a_declaration_are_never_taken_out(body: str) -> None:
    assert [text for text in removed(body) if text != "delete x++"] == []


def test_a_labelled_statement_stays_and_so_does_the_only_jump_to_its_label() -> None:
    body = "L:\n\tfor a < b {\n\t\ta++\n\t\tcontinue L\n\t}\n"
    two_jumps = (
        "L:\n\tfor a < b {\n\t\ta++\n\t\tif a == 3 {\n\t\t\tbreak L\n\t\t}\n\t\tcontinue L\n\t}\n"
    )

    # neither the loop, which has the label, nor its block and the jump, the label's only use
    assert removed(body) == ["delete a++"]
    # with two jumps either can go; the block holds both
    assert removed(two_jumps) == [
        "delete a++",
        "delete if a == 3 { ...",
        EMPTY,
        "delete break L",
        "delete continue L",
    ]
    assert removed("\tgoto L\nL:\n\ta++\n") == []


@pytest.mark.parametrize(
    ("body", "taken_out"),
    [
        # the only reading of a variable: without it Go says "declared and not used"
        ("\tv := compute(a)\n\tb = v\n", []),
        ("\tv := compute(a)\n\tb = v\n\tb += v\n", ["delete b = v", "delete b += v"]),
        ("\tvar v int\n\tb = v\n", []),
        ("\tv := 1\n\tv++\n", []),  # read by the very first thing in the statement
        # a name alone on the left of ``=`` is written, not read
        ("\tv := 1\n\tb = v\n\tv = 2\n", ["delete v = 2"]),
        # ``v++``, ``v += 1`` and ``v.x = 1`` read it
        ("\tv := 1\n\tb = v\n\tv++\n", ["delete b = v", "delete v++"]),
        ("\tv := 1\n\tb = v\n\tv += 2\n", ["delete b = v", "delete v += 2"]),
        ("\tv := point{}\n\tv.x = a\n\tv.y = b\n", ["delete v.x = a", "delete v.y = b"]),
        # a closure reads it too
        (
            "\tv := 1\n\tb = v\n\tdefer func() { b = v }()\n",
            ["delete b = v", "delete defer func() { b = v }()", "delete b = v"],
        ),
        # the variable of a loop, read only in its block: the loop goes, not what reads
        ("\tfor _, x := range xs {\n\t\tb += x\n\t}\n", ["delete for _, x := range xs { ..."]),
        ("\tfor i := range xs {\n\t\tb += i\n\t}\n", ["delete for i := range xs { ..."]),
        # read in the condition as well: the block can be emptied, the ``if`` cannot go
        (
            "\tv := compute(a)\n\tif v > 1 {\n\t\tb = v\n\t}\n",
            [EMPTY, "delete b = v"],
        ),
        # declared in the statement taken out: nothing is left to be unread
        (
            "\tif v := compute(a); v > 1 {\n\t\tb++\n\t}\n",
            ["delete if v := compute(a); v > 1 { ...", EMPTY, "delete b++"],
        ),
        # the name a type switch gives its value
        (
            "\tswitch v := any(a).(type) {\n\tcase int:\n\t\tb = v\n\t}\n",
            ["delete switch v := any(a).(type) { ..."],
        ),
        (
            "\tswitch v := any(a).(type) {\n\tcase int:\n\t\tb = v\n"
            "\tcase string:\n\t\tb = len(v)\n\t}\n",
            ["delete switch v := any(a).(type) { ...", "delete b = v", "delete b = len(v)"],
        ),
        # what a ``select`` receives
        ("\tselect {\n\tcase v := <-ch:\n\t\tb = v\n\t}\n", ["delete select { ..."]),
        # a parameter may go unread
        ("\tb = a\n\txs[0] = b\n", ["delete b = a", "delete xs[0] = b"]),
    ],
)
def test_the_only_reading_of_a_variable_is_not_taken_out(body: str, taken_out: list[str]) -> None:
    assert removed(body) == taken_out


def test_a_name_declared_again_in_another_scope_is_another_variable() -> None:
    body = "\tif v := a; v > 1 {\n\t\tb = v\n\t}\n\tv := b\n\ta = v\n"

    # the ``v`` of the ``if`` is read twice; the one after it only in the last statement
    assert removed(body) == ["delete if v := a; v > 1 { ...", EMPTY, "delete b = v"]


def test_a_name_declared_again_in_the_same_scope_is_the_same_variable() -> None:
    """``y, err := g(b)`` stores into the ``err`` there is: the ``if`` is its only reading."""
    body = "\tx, err := g(a)\n\tif err != nil {\n\t\tb++\n\t}\n\ty, err := g(b)\n\tb = x + y\n"
    read_again = body + "\tif err != nil {\n\t\tb--\n\t}\n"

    assert removed(body) == [EMPTY, "delete b++"]
    assert removed(read_again)[:3] == ["delete if err != nil { ...", EMPTY, "delete b++"]


def test_the_value_of_a_type_switch_is_the_name_outside_it() -> None:
    """In ``switch v := v.(type)`` the ``v`` read is the one declared before: the switch is its
    only reading."""
    body = "\tv := any(a)\n\tswitch v := v.(type) {\n\tcase int:\n\t\tb = v\n\t}\n"
    # and in the cases it is the name the switch gives: the first ``b = v`` is the only reading
    # of the ``v`` outside, the second of the one of the switch
    other_value = "\tv := a\n\tb = v\n\tswitch v := any(b).(type) {\n\tcase int:\n\t\tb = v\n\t}\n"

    assert removed(body) == []
    assert removed(other_value) == ["delete switch v := any(b).(type) { ..."]


def test_a_label_is_of_the_function_it_is_written_in() -> None:
    """The function inside has a label of the same name: each has one jump, and neither goes."""
    body = (
        "L:\n\tfor a < b {\n\t\ta++\n"
        "\t\tgo func() {\n\t\tL:\n\t\t\tfor {\n\t\t\t\tbreak L\n\t\t\t}\n\t\t}()\n"
        "\t\tcontinue L\n\t}\n"
    )

    assert removed(body) == ["delete a++", "delete go func() { ..."]


IMPORTS = (
    'package p\n\nimport (\n\t"C"\n\t"strings"\n\tu "unicode"\n'
    '\t"gopkg.in/yaml.v3"\n\t"example.com/chi/v5"\n\t"k8s.io/api/core/v1"\n'
    '\t"example.com/go-multierror"\n\t"example.com/jwt-go"\n)\n\n'
)


@pytest.mark.parametrize(
    ("body", "taken_out"),
    [
        ("\ts = strings.TrimSpace(s)\n", []),
        (
            "\ts = strings.TrimSpace(s)\n\ts = strings.ToUpper(s)\n",
            ["delete s = strings.TrimSpace(s)", "delete s = strings.ToUpper(s)"],
        ),
        ("\tif u.IsUpper(r) {\n\t\ts = string(r)\n\t}\n", [EMPTY, "delete s = string(r)"]),
        # the name is the one the package declares, and the path only suggests it
        ("\tyaml.Unmarshal(nil, &s)\n", []),
        ("\tchi.Use(s)\n", []),
        ("\tv1.Register(s)\n", []),
        ("\tmultierror.Append(nil, nil)\n", []),
        ("\tjwt.Parse(s)\n", []),
        ("\tchi.Use(s)\n\tchi.Use(s)\n", ["delete chi.Use(s)", "delete chi.Use(s)"]),
        # Go does not ask that the import of cgo be used
        ("\tC.free(nil)\n", ["delete C.free(nil)"]),
        # in a type as much as in a call
        (
            "\ts = strings.TrimSpace(s)\n\tvar b strings.Builder\n\t_ = b\n",
            ["delete s = strings.TrimSpace(s)"],
        ),
        # a variable of the same name hides the import
        (
            "\tstrings := s\n\ts = strings + s\n\ts += strings\n",
            ["delete s = strings + s", "delete s += strings"],
        ),
    ],
)
def test_the_only_use_of_an_import_is_not_taken_out(body: str, taken_out: list[str]) -> None:
    source = IMPORTS + "func f(s string, r rune) string {\n" + body + "\treturn s\n}\n"

    assert of(source) == taken_out


@pytest.mark.parametrize(
    "imports", ['\t"unicode"\n\t"unicode/utf8"\n', '\t"unicode/utf8"\n\t"unicode"\n']
)
def test_a_name_is_of_the_import_whose_path_ends_with_it(imports: str) -> None:
    """``unicode`` is the last part of one path and the part before the last of the other: the
    one use of it is of the first, whichever comes first in the file."""
    source = (
        f"package p\n\nimport (\n{imports})\n\nfunc f(r rune, n int) int {{\n"
        "\tn += utf8.RuneLen(r)\n\tn += utf8.RuneLen(r)\n"
        "\tif unicode.IsUpper(r) {\n\t\tn++\n\t}\n\treturn n\n}\n"
    )

    assert of(source) == [
        "delete n += utf8.RuneLen(r)",
        "delete n += utf8.RuneLen(r)",
        EMPTY,
        "delete n++",
    ]


def test_a_variable_of_the_package_may_go_unread() -> None:
    source = "package p\n\nvar calls int\n\nfunc f(a int) int {\n\tcalls++\n\treturn a\n}\n"

    assert of(source) == ["delete calls++"]


def test_what_a_function_that_returns_has_to_end_with_is_not_taken_out() -> None:
    """Without it Go says "missing return": the last statement and, down its branches, the last
    of each."""
    branches = (
        "package p\n\nfunc f(a int) int {\n"
        "\tif a > 0 {\n\t\ta++\n\t\treturn a\n\t} else if a < 0 {\n\t\ta--\n\t\tpanic(a)\n"
        "\t} else {\n\t\tswitch a {\n\t\tcase 0:\n\t\t\ta = 1\n\t\t\tpanic(a)\n"
        "\t\tdefault:\n\t\t\tpanic(a) // a comment is no statement\n\t\t}\n\t}\n}\n"
    )
    loop = (
        "package p\n\nfunc f(c chan int) int {\n"
        "\tfor {\n\t\tv := <-c\n\t\tif v > 0 {\n\t\t\treturn v\n\t\t}\n\t}\n}\n"
    )
    literal = (
        HEAD + "\tg := func() int {\n\t\tb++\n\t\tpanic(b)\n\t}\n\ta = g()\n\ta += g()\n" + TAIL
    )

    assert of(branches) == ["delete a++", "delete a--", "delete a = 1"]
    # the loop stays, and what is in it is not the end of the function: its block can be emptied
    assert of(loop) == [EMPTY, EMPTY]
    assert of(literal) == ["delete b++", "delete a = g()", "delete a += g()"]


def test_the_last_statement_of_a_function_that_returns_nothing_is_taken_out() -> None:
    body = "\tif a != nil {\n\t\t*a = 1\n\t} else {\n\t\tpanic(a)\n\t}\n"
    source = "package p\n\nfunc f(a *int) {\n" + body + "}\n"

    assert of(source) == [
        "delete if a != nil { ...",
        EMPTY,
        "delete *a = 1",
        EMPTY,
        "delete panic(a)",
    ]


@pytest.mark.parametrize(
    ("body", "taken_out"),
    [
        ('\tlog.Print("x")\n', []),
        ("\tfmt.Println(a)\n", []),
        ("\ttime.Sleep(wait)\n", []),
        # a compound node that is arid is neither taken out nor emptied
        ('\tif a > b {\n\t\tlog.Print("x")\n\t}\n', []),
        ('\tfor a < b {\n\t\tlog.Print("x")\n\t}\n', []),
        ("\tif a > b {\n\t}\n", []),
        ("\tif v, ok := cache[a]; ok {\n\t\treturn v\n\t}\n", []),
        # one that does something besides is, and the arid statement in it stays
        ('\tif a > b {\n\t\tlog.Print("x")\n\t\tb++\n\t}\n', [IF, EMPTY, "delete b++"]),
        # the function handed to a log line is code of its own
        ("\tlog.Print(func() int {\n\t\tb++\n\t\treturn b\n\t}())\n", ["delete b++"]),
    ],
)
def test_what_is_arid_is_not_taken_out(body: str, taken_out: list[str]) -> None:
    assert removed(body) == taken_out


@pytest.mark.parametrize(
    "body",
    [
        "\txs = make([]int, 0, a)\n",
        "\twait = 20 * time.Second\n",
        "\twait = time.Minute\n",
        "\t<-time.After(wait)\n",
        "\ttimer = time.NewTimer(wait)\n",
        "\ttime.AfterFunc(wait, done)\n",
        "\tctx, stop = context.WithTimeout(ctx, wait)\n",
    ],
)
def test_a_statement_that_only_reserves_memory_or_says_how_long_is_not_taken_out(body: str) -> None:
    assert removed(body) == []


@pytest.mark.parametrize(
    "body",
    [
        '\terr = errors.New("no")\n',
        '\terr = fmt.Errorf("no %d", a)\n',
        '\tpanic("no")\n',
        # more than memory or time is made
        "\txs, b = make([]int, a), a\n",
        "\twait = limit(20 * time.Second)\n",
        "\ta = len(make([]int, b))\n",
    ],
)
def test_a_statement_that_makes_an_error_or_more_than_memory_and_time_is_taken_out(
    body: str,
) -> None:
    assert removed(body) == [f"delete {body.strip()}"]


def test_a_site_says_what_goes_and_what_is_left_in_its_place() -> None:
    source = HEAD + "\tif a > b {\n\t\tb++\n\t} else {\n\t\tb--\n\t}\n" + TAIL
    whole, first, inc, second, dec = sites(source)

    assert [(s.line, s.category, s.family, s.function) for s in (whole, first, inc)] == [
        (4, "statement", "SBR", "f"),
        (4, "block", "SBR", "f"),
        (5, "statement", "SBR", "f"),
    ]
    assert (second.line, dec.line) == (6, 7)
    assert apply_site(source, whole) == HEAD + "\t\n" + TAIL
    assert apply_site(source, first) == HEAD + "\tif a > b {} else {\n\t\tb--\n\t}\n" + TAIL
    assert apply_site(source, second) == HEAD + "\tif a > b {\n\t\tb++\n\t} else {}\n" + TAIL
    assert apply_site(source, dec) == HEAD + "\tif a > b {\n\t\tb++\n\t} else {\n\t\t\n\t}\n" + TAIL


def test_a_block_is_reached_by_the_test_that_runs_its_first_statement() -> None:
    """The line a block opens on is the one of the ``if``, which runs whether the block does or
    not."""
    source = HEAD + "\tif a > b {\n\t\t// why\n\t\tb++\n\t} else {\n\t\tb--\n\t}\n" + TAIL
    whole, first, inc, second, dec = sites(source)

    assert (first.line, first.lines) == (4, (6,))
    assert (second.line, second.lines) == (7, (8,))
    assert [s.lines for s in (whole, inc, dec)] == [(4,), (6,), (8,)]


def test_of_a_statement_of_several_lines_the_first_is_shown() -> None:
    one = Site(3, 10, 13, "b++", "", "statement", "f")
    several = Site(3, 10, 40, "if a > b {  \n\t\tb++\n\t}", "", "statement", "f")
    block = Site(3, 20, 40, "{\n\t\tb++\n\t}", "{}", "block", "f", inside=4)

    assert one.description == "delete b++"
    assert several.description == "delete if a > b { ..."
    assert block.description == "empty the block"


def test_a_statement_outside_every_declared_function_is_no_site() -> None:
    source = "package p\n\nvar g = func(a int) {\n\ta++\n\tprintln(a)\n}\n"

    assert sites(source) == []


def test_the_sites_of_the_mutator_hold_no_statement() -> None:
    source = HEAD + "\tb++\n" + TAIL

    assert [site.family for site in discover(source, "p.go")] == []
    assert [site.family for site in productive(source, "p.go")] == ["SBR"]


def test_a_language_whose_mutants_are_not_of_the_forja_gets_no_statement() -> None:
    source = "def f(a, b):\n    b += 1\n    return a - b\n"

    assert [site.family for site in productive(source, "m.py")] == ["UOI", "AOR"]
