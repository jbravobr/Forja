"""The choice of the mutants: one for a line, seven for a file, drawn from the seed and the text."""

from forja.mutation.choice import PER_FILE, choose, one_for_each_place
from forja.mutation.model import Site

CATEGORIES = ("arithmetic", "logical", "comparison", "unary", "statement")  # one of each family


def site(line: int, start: int, category: str = "arithmetic") -> Site:
    return Site(line, start, start + 1, "+", "-", category, "f")


def text(lines: int) -> str:
    return "".join(f"x{n} = a{n} + b{n}\n" for n in range(1, lines + 1))


def test_a_line_gets_one_mutant_whatever_the_places_it_has() -> None:
    sites = [site(1, 5), site(1, 9, "logical"), site(2, 20)]

    chosen = choose(sites, text(2), "m.go", "seed")

    assert [found.line for found in chosen] == [1, 2]


def test_of_the_family_drawn_the_first_place_of_the_line_is_the_one() -> None:
    sites = [site(1, 9), site(1, 5), site(1, 7)]

    (chosen,) = choose(sites, text(1), "m.go", "seed")

    assert chosen.start == 5


def test_the_family_of_a_line_is_drawn_from_the_seed_and_the_same_seed_draws_the_same() -> None:
    sites = [site(1, 5 + place, category) for place, category in enumerate(CATEGORIES)]

    def drawn(seed: str) -> str | None:
        (chosen,) = choose(sites, text(1), "m.go", seed)
        return chosen.family

    families = {drawn(str(seed)) for seed in range(40)}
    assert families == {"AOR", "LCR", "ROR", "UOI", "SBR"}
    assert all(drawn(str(seed)) == drawn(str(seed)) for seed in range(40))


def test_the_draw_of_a_line_is_from_its_own_text_and_not_from_the_line_after_it() -> None:
    sites = [site(1, 5 + place, category) for place, category in enumerate(CATEGORIES)]

    def drawn(source: str, seed: int) -> str | None:
        (chosen,) = choose(sites, source, "m.go", str(seed))
        return chosen.family

    seeds = range(40)
    assert all(drawn("x = a + b\nfirst\n", s) == drawn("x = a + b\nsecond\n", s) for s in seeds)
    assert any(drawn("x = a + b\nsame\n", s) != drawn("y = c + d\nsame\n", s) for s in seeds)


def test_a_file_gets_seven_mutants_at_most_in_the_order_of_the_file() -> None:
    sites = [site(line, line * 10) for line in range(1, 21)]

    chosen = choose(sites, text(20), "m.go", "seed")
    lines = [found.line for found in chosen]

    assert len(chosen) == PER_FILE == 7
    assert lines == sorted(lines)
    assert lines == [found.line for found in choose(sites, text(20), "m.go", "seed")]
    # which seven depends on the seed: no run always leaves the same lines out
    assert {tuple(f.line for f in choose(sites, text(20), "m.go", str(s))) for s in range(10)} != {
        tuple(lines)
    }


def test_seven_or_fewer_candidate_lines_are_all_kept() -> None:
    sites = [site(line, line * 10) for line in range(1, 8)]

    assert [found.line for found in choose(sites, text(7), "m.go", "seed")] == list(range(1, 8))


def test_the_draw_follows_the_text_of_a_line_when_the_lines_around_it_move() -> None:
    """The mutant the test author was told of is the one judged again, though the file grew."""
    before = text(12)
    after = "// a comment\n" + before
    sites = [
        site(line, line * 10 + place, category)
        for line in range(1, 13)
        for place, category in enumerate(CATEGORIES)
    ]
    moved = [Site(s.line + 1, s.start, s.end, s.original, s.mutant, s.category, "f") for s in sites]

    first = choose(sites, before, "m.go", "seed")
    second = choose(moved, after, "m.go", "seed")

    assert [(s.line + 1, s.start, s.family) for s in first] == [
        (s.line, s.start, s.family) for s in second
    ]


def test_another_file_draws_for_itself() -> None:
    sites = [site(line, line * 10) for line in range(1, 21)]
    lines = {
        tuple(found.line for found in choose(sites, text(20), f"m{number}.go", "seed"))
        for number in range(10)
    }

    assert len(lines) > 1


def variant(line: int, start: int, mutant: str, category: str = "arithmetic") -> Site:
    return Site(line, start, start + 1, "+", mutant, category, "f")


def test_of_the_changes_a_tool_can_make_to_the_same_code_one_is_kept_for_each_family() -> None:
    sites = [
        variant(1, 5, "-"),
        variant(1, 5, "*"),
        variant(1, 5, "/"),
        variant(1, 5, "", "statement"),  # another family in the same place
        variant(2, 20, "-"),  # another place
    ]

    kept = one_for_each_place(sites, text(2), "m.py", "seed")

    assert [(s.line, s.start, s.family) for s in kept] == [
        (1, 5, "AOR"),
        (1, 5, "SBR"),
        (2, 20, "AOR"),
    ]
    assert kept[0] in sites[:3] and kept[1:] == sites[3:]


def test_the_change_kept_is_drawn_from_the_seed_and_the_same_seed_draws_the_same() -> None:
    sites = [variant(1, 5, mutant) for mutant in ("-", "*", "/", "//", "%")]

    def drawn(seed: str) -> str:
        (kept,) = one_for_each_place(sites, text(1), "m.py", seed)
        return kept.mutant

    assert {drawn(str(seed)) for seed in range(60)} == {"-", "*", "/", "//", "%"}
    assert all(drawn(str(seed)) == drawn(str(seed)) for seed in range(60))
    # whatever order the tool listed them in
    (backwards,) = one_for_each_place(sites[::-1], text(1), "m.py", "7")
    assert backwards.mutant == drawn("7")


def test_the_change_kept_follows_the_text_of_the_line_and_the_file() -> None:
    sites = [variant(1, 5, mutant) for mutant in ("-", "*", "/", "//", "%")]
    moved = [Site(2, s.start, s.end, s.original, s.mutant, s.category, "f") for s in sites]

    def drawn(candidates: list[Site], source: str, path: str = "m.py") -> list[str]:
        return [
            one_for_each_place(candidates, source, path, str(seed))[0].mutant for seed in range(8)
        ]

    here = drawn(sites, text(1))
    assert drawn(moved, "# a comment\n" + text(1)) == here  # the same line, one line below
    assert drawn(sites, "y = c + d\n") != here
    assert drawn(sites, text(1), "n.py") != here


def test_a_place_of_no_operator_family_is_no_candidate() -> None:
    sites = [site(1, 5, "optional"), site(2, 20, "optional"), site(2, 25)]

    chosen = choose(sites, text(2), "m.ts", "seed")

    assert [(found.line, found.start) for found in chosen] == [(2, 25)]
    assert choose(sites[:2], text(2), "m.ts", "seed") == []
