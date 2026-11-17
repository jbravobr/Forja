"""The mutants cosmic-ray can make, chosen by the method before any runs: the family of each
change its operators name, the changes that are not run, and the arid nodes of Python, where no
mutant is chosen."""

import dataclasses

import pytest

from forja.core.reports import MutantStatus, ToolMutant
from forja.mutation.choice import PER_FILE
from forja.mutation.tool import chosen, cosmic_ray_change, makeable
from tests.mutation.test_tool import at

PATH = "m.py"
HEAD = "def f(a, b, rows, key, cache, log):\n"
TAIL = "    return a\n"
BINARY = "core/ReplaceBinaryOperator_"
COMPARISON = "core/ReplaceComparisonOperator_"
UNARY = "core/ReplaceUnaryOperator_"
NUMBER = "core/NumberReplacer"
ADD_NOT = "core/AddNot"
ADD_SUB = f"{BINARY}Add_Sub"
NAME = "a" * 32


def can(
    source: str, target: str, operator: str = ADD_SUB, offset: str = "", name: str = NAME
) -> ToolMutant:
    """The mutant cosmic-ray lists for the first ``target`` of ``source``: not run yet."""
    listed = at(source, target, operator, offset, status=MutantStatus.PENDING, path=PATH)
    return dataclasses.replace(listed, id=name)


def picked(source: str, *mutants: ToolMutant) -> list[str]:
    return [site.description for site, _ in chosen(mutants, source, PATH, "seed")]


def run(body: str, target: str, operator: str = ADD_SUB, offset: str = "") -> list[str]:
    """What is chosen of one mutant cosmic-ray lists in ``target``, inside a function."""
    source = HEAD + body + TAIL
    return picked(source, can(source, target, operator, offset))


def in_module(source: str, target: str, operator: str = ADD_SUB, offset: str = "") -> list[str]:
    return picked(source, can(source, target, operator, offset))


# -- the family of each change ---------------------------------------------------------------------


@pytest.mark.parametrize(
    ("body", "target", "operator", "offset", "family", "change"),
    [
        ("    n = a + b\n", "+", ADD_SUB, "", "AOR", "+ -> -"),
        ("    n = a // b\n", "//", f"{BINARY}FloorDiv_Mod", "", "AOR", "// -> %"),
        ("    n = a ** b\n", "**", f"{BINARY}Pow_Mul", "", "AOR", "** -> *"),
        ("    n = a | b\n", "|", f"{BINARY}BitOr_BitAnd", "", "AOR", "| -> &"),
        ("    n = a ^ b\n", "^", f"{BINARY}BitXor_BitOr", "", "AOR", "^ -> |"),
        ("    n = a << b\n", "<<", f"{BINARY}LShift_RShift", "", "AOR", "<< -> >>"),
        ("    n = a > b\n", ">", f"{COMPARISON}Gt_GtE", "", "ROR", "> -> >="),
        ("    n = a == b\n", "==", f"{COMPARISON}Eq_NotEq", "", "ROR", "== -> !="),
        ("    n = a is b\n", "is", f"{COMPARISON}Is_IsNot", "", "ROR", "is -> is not"),
        ("    n = a is not b\n", "is not", f"{COMPARISON}IsNot_Is", "", "ROR", "is not -> is"),
        ("    n = a and b\n", "and", "core/ReplaceAndWithOr", "", "LCR", "and -> or"),
        ("    n = a or b\n", "or", "core/ReplaceOrWithAnd", "", "LCR", "or -> and"),
        ("    n = -a\n", "-", f"{UNARY}USub_UAdd", "", "UOI", "- -> +"),
        ("    n = -a\n", "-", f"{UNARY}Delete_USub", "", "UOI", "delete -"),
        ("    n = ~a\n", "~", f"{UNARY}Invert_USub", "", "UOI", "~ -> -"),
        ("    n = not a\n", "not", f"{UNARY}Delete_Not", "", "UOI", "delete not"),
        ("    n = -a\n", "-", f"{UNARY}USub_Not", "", "UOI", "- -> not"),
        ("    n = True\n", "True", "core/ReplaceTrueWithFalse", "", "UOI", "True -> False"),
        ("    n = False\n", "False", "core/ReplaceFalseWithTrue", "", "UOI", "False -> True"),
        ("    if a > b:\n        n = 1\n", "a > b", ADD_NOT, "", "UOI", "a > b -> not a > b"),
        ("    n = a if b else key\n", "b", ADD_NOT, "", "UOI", "b -> not b"),
        ("    n = 10\n", "10", NUMBER, "+1", "UOI", "10 -> 11"),
        ("    n = 10\n", "10", NUMBER, "-1", "UOI", "10 -> 9"),
        ("    n = 0x1F\n", "0x1F", NUMBER, "+1", "UOI", "0x1F -> 32"),
        ("    n = 2.5\n", "2.5", NUMBER, "-1", "UOI", "2.5 -> 1.5"),
        # the loop that never runs its body
        (
            "    for x in things:\n        a = a * x\n",
            "things",
            "core/ZeroIterationForLoop",
            "",
            "SBR",
            "empty the block",
        ),
    ],
)
def test_each_change_of_cosmic_ray_is_of_a_family_of_the_method(
    body: str, target: str, operator: str, offset: str, family: str, change: str
) -> None:
    source = HEAD + body + TAIL

    ((site, name),) = chosen([can(source, target, operator, offset)], source, PATH, "seed")

    assert (site.family, site.description, name) == (family, change, NAME)


@pytest.mark.parametrize(
    "operator",
    [
        # a change that breaks the types of the operands, or may never end, is killed by any test
        # that runs the line
        f"{BINARY}Add_Pow",
        f"{BINARY}Mul_Pow",
        f"{BINARY}Add_BitOr",
        f"{BINARY}BitOr_Add",
        f"{BINARY}BitAnd_LShift",
        f"{BINARY}LShift_BitAnd",
        f"{BINARY}Add_LShift",
        f"{BINARY}Pow_BitXor",
        f"{BINARY}Pow_RShift",
        f"{COMPARISON}Eq_Is",
        f"{COMPARISON}Is_Eq",
        f"{COMPARISON}IsNot_NotEq",
        f"{COMPARISON}Lt_IsNot",
        # of no family of the method
        "core/ReplaceBreakWithContinue",
        "core/ReplaceContinueWithBreak",
        "core/ExceptionReplacer",
        "core/RemoveDecorator",
        "core/VariableReplacer",
        "core/VariableInserter",
        "core/NoOp",
        # what cosmic-ray does not name
        f"{UNARY}USub_Nothing",
        f"{BINARY}Add",
        f"{BINARY}_Sub",
        "someone/Else",
    ],
)
def test_a_change_of_no_family_of_the_method_is_not_run(operator: str) -> None:
    assert cosmic_ray_change(operator, "x", "") is None
    assert run("    n = a + b\n", "+", operator) == []


@pytest.mark.parametrize(
    ("operator", "written"),
    [
        (f"{BINARY}{before}_{after}", sign)
        for group in (
            {"Add": "+", "Sub": "-", "Mul": "*", "Div": "/", "FloorDiv": "//", "Mod": "%"},
            {"BitOr": "|", "BitAnd": "&", "BitXor": "^"},
            {"LShift": "<<", "RShift": ">>"},
        )
        for before in group
        for after, sign in group.items()
        if before != after
    ],
)
def test_an_operator_is_changed_into_every_other_of_its_own_kind(
    operator: str, written: str
) -> None:
    assert cosmic_ray_change(operator, "?", "") == ("arithmetic", written)


@pytest.mark.parametrize(
    ("operator", "written"),
    [
        (f"{COMPARISON}{before}_{after}", sign)
        for group in (
            {"Eq": "==", "NotEq": "!=", "Lt": "<", "LtE": "<=", "Gt": ">", "GtE": ">="},
            {"Is": "is", "IsNot": "is not"},
        )
        for before in group
        for after, sign in group.items()
        if before != after
    ],
)
def test_a_comparison_is_changed_into_every_other_of_its_own_kind(
    operator: str, written: str
) -> None:
    assert cosmic_ray_change(operator, "?", "") == ("comparison", written)


def test_a_number_that_is_no_number_still_says_what_is_made_of_it() -> None:
    assert cosmic_ray_change(NUMBER, "ten", "+1") == ("constant", "ten + 1")
    assert cosmic_ray_change(NUMBER, "ten", "-1") == ("constant", "ten - 1")
    assert cosmic_ray_change(NUMBER, "1j", "+1") == ("constant", "(1+1j)")


# -- which of the listed mutants run ---------------------------------------------------------------


def test_only_a_mutant_that_waits_to_run_and_has_a_name_is_chosen() -> None:
    source = HEAD + "    n = a + b\n" + TAIL
    waits = can(source, "+")

    assert picked(source, dataclasses.replace(waits, status=MutantStatus.SURVIVED)) == []
    assert picked(source, dataclasses.replace(waits, status=MutantStatus.KILLED)) == []
    assert picked(source, dataclasses.replace(waits, id="")) == []
    assert picked(source, dataclasses.replace(waits, file="other.py")) == []
    assert picked(source, waits) == ["+ -> -"]


def test_a_mutant_out_of_the_text_is_not_chosen() -> None:
    source = HEAD + "    n = a + b\n" + TAIL
    beyond = ToolMutant(PATH, 30, 1, 30, 2, ADD_SUB, "", MutantStatus.PENDING, NAME)
    empty = ToolMutant(PATH, 2, 5, 2, 5, ADD_SUB, "", MutantStatus.PENDING, NAME)

    assert picked(source, beyond) == []
    assert picked(source, empty) == []


def test_a_mutant_in_the_last_line_of_a_file_that_ends_without_a_line_break_is_chosen() -> None:
    source = "n = a + b"

    assert in_module(source, "+") == ["+ -> -"]


def test_of_the_changes_of_one_operator_one_runs_and_it_comes_with_its_name() -> None:
    source = HEAD + "    n = a + b\n" + TAIL
    names = {"Sub": "1" * 32, "Mul": "2" * 32, "Div": "3" * 32, "Mod": "4" * 32}
    listed = [can(source, "+", f"{BINARY}Add_{to}", name=name) for to, name in names.items()]
    signs = {"Sub": "-", "Mul": "*", "Div": "/", "Mod": "%"}

    def drawn(seed: str) -> tuple[str, str]:
        ((site, name),) = chosen(listed, source, PATH, seed)
        return site.mutant, name

    found = {drawn(str(seed)) for seed in range(40)}
    assert found == {(signs[to], name) for to, name in names.items()}
    assert drawn("7") == drawn("7")


def test_a_line_gets_one_mutant_and_a_file_seven() -> None:
    lines = [f"    n{number} = a + {number} > b\n" for number in range(10, 22)]
    source = HEAD + "".join(lines) + TAIL
    listed = []
    for number in range(10, 22):
        text = f"a + {number} > b"
        at_line = source.index(text)
        for target, operator in (("+", ADD_SUB), (">", f"{COMPARISON}Gt_GtE")):
            mutant = can(source[: at_line + len(text)], target, operator)
            # the place of the token in this line, not in the first one that has it
            column = at_line - source.rfind("\n", 0, at_line) + text.index(target)
            line = source.count("\n", 0, at_line) + 1
            listed.append(
                dataclasses.replace(
                    mutant,
                    line=line,
                    end_line=line,
                    column=column,
                    end_column=column + len(target),
                    id=f"{number:02}{target == '+':d}".ljust(32, "0"),
                )
            )

    found = chosen(listed, source, PATH, "seed")

    assert len(found) == PER_FILE
    assert len({site.line for site, _ in found}) == PER_FILE
    assert {site.family for site, _ in found} <= {"AOR", "ROR"}
    assert len({name for _, name in found}) == PER_FILE


def test_a_file_the_rules_cannot_read_is_refused_as_by_discover() -> None:
    with pytest.raises(SyntaxError):
        chosen([], "def f(:\n", PATH, "seed")
    with pytest.raises(ValueError, match="no grammar"):
        chosen([], "x", "notes.txt", "seed")


# -- arid code -------------------------------------------------------------------------------------


@pytest.mark.parametrize(
    "body",
    [
        '    log.info("%s", a + b)\n',
        "    LOG.warning(a + b)\n",
        "    self._logger.debug(a + b)\n",
        "    logging.error(a + b)\n",
        "    logger.exception(a + b)\n",
        "    log.critical(a + b)\n",
        "    print(a + b)\n",
        "    sys.stdout.write(str(a + b))\n",
        "    sys.stderr.write(str(a + b))\n",
        "    time.sleep(a + b)\n",
        "    sleep(a + b)\n",
        "    (time.sleep(a + b))\n",
        "    assert a + b, key\n",
        '    parser.add_argument("--n", default=a + b)\n',
        '    flags.DEFINE_integer("n", a + b, "how many")\n',
    ],
)
def test_a_statement_no_unit_test_looks_at_holds_no_mutant(body: str) -> None:
    assert run(body, "+") == []


def test_an_awaited_sleep_holds_no_mutant() -> None:
    source = "async def f(a, b):\n    await asyncio.sleep(a + b)\n    return a\n"

    assert in_module(source, "+") == []


@pytest.mark.parametrize(
    "body",
    [
        "    n = a + b\n",
        "    store.save(a + b)\n",
        "    log.append(a + b)\n",  # the log of a ledger may be what the code is for
        "    ledger.log(a + b)\n",
        "    logging.getLogger(a + b)\n",
        "    printer(a + b)\n",
        "    worker.sleep(a + b)\n",
        "    sys.stdout.flush(a + b)\n",
        "    flags.lookup(a + b)\n",
        "    n = str(a + b)\n",
        "    handlers[0](a + b)\n",  # what is called has no name
    ],
)
def test_a_statement_like_any_other_keeps_its_mutant(body: str) -> None:
    assert run(body, "+") == ["+ -> -"]


def test_a_function_written_inside_arid_code_is_not_arid_for_that() -> None:
    assert run("    log.info(sorted(rows, key=lambda x: x + 1))\n", "+") == ["+ -> -"]


@pytest.mark.parametrize(
    "body",
    [
        '    raise ValueError("no %d" % (a + b))\n',
        "    err = errors.NotFoundError(a + b)\n",
        "    raise TooManyException(a + b)\n",
    ],
)
def test_the_text_of_an_error_holds_no_mutant(body: str) -> None:
    assert run(body, "+") == []


def test_anything_else_that_is_made_keeps_its_mutant() -> None:
    assert run("    n = Errors(a + b)\n", "+") == ["+ -> -"]


@pytest.mark.parametrize(
    "source",
    [
        "def g(n=10):\n    return n\n",
        "def g(n: int = 10) -> int:\n    return n\n",
        "class C:\n    def g(self, *, n=10):\n        return n\n",
        "g = lambda n=10: n\n",
    ],
)
def test_the_default_value_of_a_parameter_holds_no_mutant(source: str) -> None:
    assert in_module(source, "10", NUMBER, "+1") == []


def test_the_value_handed_to_a_call_keeps_its_mutant() -> None:
    assert in_module("def g():\n    return h(n=10)\n", "10", NUMBER, "+1") == ["10 -> 11"]


@pytest.mark.parametrize("name", ["__eq__", "__hash__", "__repr__", "__str__"])
def test_a_method_that_says_what_an_object_is_holds_no_mutant(name: str) -> None:
    source = f"class C:\n    def {name}(self, other):\n        return self.a + other.a\n"

    assert in_module(source, "+") == []


def test_a_method_with_any_other_name_keeps_its_mutant() -> None:
    source = "class C:\n    def equal(self, other):\n        return self.a + other.a\n"

    assert in_module(source, "+") == ["+ -> -"]


@pytest.mark.parametrize(
    "check",
    ['__name__ == "__main__"', "__name__ == '__main__'", '"__main__" == __name__'],
)
def test_the_main_check_holds_no_mutant_and_neither_does_what_it_runs(check: str) -> None:
    source = f"def main(n):\n    return n\n\n\nif {check}:\n    main(1 + 2)\n"

    assert in_module(source, check, ADD_NOT) == []
    assert in_module(source, "==", f"{COMPARISON}Eq_NotEq") == []
    assert in_module(source, "+") == []


def test_another_check_of_the_name_keeps_its_mutant() -> None:
    source = 'def main(n):\n    return n\n\n\nif __name__ == "worker":\n    main(1 + 2)\n'

    assert in_module(source, "+") == ["+ -> -"]


def test_the_lookup_of_a_cache_holds_no_mutant() -> None:
    body = "    if key in cache:\n        return cache[key]\n"

    assert run(body, "key in cache", ADD_NOT) == []


@pytest.mark.parametrize(
    "body",
    [
        "    if key in cache:\n        return cache[b]\n",  # another key
        "    if key in cache:\n        return rows[key]\n",  # another map
        "    if key in cache:\n        return cache[key]\n    else:\n        a = b\n",
        "    if key in cache:\n        a = b\n        return cache[key]\n",
        "    if key in cache:\n        return key\n",
        "    if key in cache:\n        return\n",
        "    if key not in cache:\n        return cache[key]\n",
        "    if key in cache in rows:\n        return cache[key]\n",
    ],
)
def test_an_if_that_only_looks_like_the_lookup_of_a_cache_keeps_its_mutant(body: str) -> None:
    condition = body.splitlines()[0].removeprefix("    if ").removesuffix(":")

    assert run(body, condition, ADD_NOT) == [f"{condition} -> not {condition}"]


@pytest.mark.parametrize(
    "body",
    [
        '    if a > b:\n        log.info("more")\n',
        '    if a > b:\n        log.info("more")\n    else:\n        print("less")\n',
        '    if a > b:\n        pass\n    elif key:\n        log.info("more")\n',
        "    if a > b:\n        pass\n",
        "    while a > b:\n        time.sleep(1)\n",
        "    if a > b:\n        (print(a))\n",  # in parentheses, it is the same call
        "    if a > b:\n        import late\n",
        '    if key:\n        if a > b:\n            log.info("more")\n',
        "    try:\n        if a > b:\n            pass\n    except KeyError:\n        pass\n"
        "    finally:\n        log.info(1)\n",
        "    with lock:\n        if a > b:\n            print(a)\n",
    ],
)
def test_a_compound_statement_with_only_arid_bodies_holds_no_mutant(body: str) -> None:
    assert run(body, ">", f"{COMPARISON}Gt_GtE") == []
    assert run(body, "a > b", ADD_NOT) == []


@pytest.mark.parametrize(
    "body",
    [
        '    if a > b:\n        log.info("more")\n        a = b\n',
        '    if a > b:\n        log.info("more")\n    else:\n        a = b\n',
        "    if a > b:\n        pass\n    elif key:\n        a = b\n",
        "    while a > b:\n        a = a - 1\n",
        "    if a > b:\n        return b\n",
        "    try:\n        if a > b:\n            a = b\n    except KeyError:\n        pass\n",
    ],
)
def test_a_compound_statement_that_does_something_keeps_its_mutant(body: str) -> None:
    assert run(body, ">", f"{COMPARISON}Gt_GtE") == ["> -> >="]


def test_a_match_whose_cases_only_log_holds_no_mutant_and_one_that_does_something_does() -> None:
    logs = "    match a + b:\n        case 1:\n            log.info(key)\n        case _:\n"
    logs += "            pass\n"
    works = logs.replace("pass", "a = b")

    assert run(logs, "+") == []
    assert run(works, "+") == ["+ -> -"]


def test_a_loop_that_only_logs_is_not_emptied() -> None:
    logs = "    for x in things:\n        log.info(x)\n"
    works = "    for x in things:\n        log.info(x)\n        a = a * x\n"

    assert run(logs, "things", "core/ZeroIterationForLoop") == []
    assert run(works, "things", "core/ZeroIterationForLoop") == ["empty the block"]


@pytest.mark.parametrize(
    ("comparison", "target", "operator", "offset"),
    [
        ("len(rows) > 0", ">", f"{COMPARISON}Gt_GtE", ""),  # always true
        ("len(rows) > 0", ">", f"{COMPARISON}Gt_Lt", ""),  # never true
        ("len(rows) == 0", "==", f"{COMPARISON}Eq_Lt", ""),
        ("0 < len(rows)", "<", f"{COMPARISON}Lt_LtE", ""),
        ("0 < len(rows)", "<", f"{COMPARISON}Lt_Gt", ""),
        ("len(rows) > 0", "0", NUMBER, "-1"),  # the same as ``>=``
        ("0 < len(rows)", "0", NUMBER, "-1"),
    ],
)
def test_a_length_against_zero_is_not_made_always_or_never_true(
    comparison: str, target: str, operator: str, offset: str
) -> None:
    assert run(f"    n = {comparison}\n", target, operator, offset) == []


@pytest.mark.parametrize(
    ("comparison", "target", "operator", "offset", "change"),
    [
        ("len(rows) > 0", ">", f"{COMPARISON}Gt_Eq", "", "> -> =="),
        ("len(rows) > 0", ">", f"{COMPARISON}Gt_LtE", "", "> -> <="),
        ("len(rows) > 0", "0", NUMBER, "+1", "0 -> 1"),
        ("0 < len(rows)", "<", f"{COMPARISON}Lt_GtE", "", "< -> >="),
        ("len(rows) > 1", ">", f"{COMPARISON}Gt_GtE", "", "> -> >="),  # not against zero
        ("len(rows) > b", ">", f"{COMPARISON}Gt_Lt", "", "> -> <"),
        ("size(rows) > 0", ">", f"{COMPARISON}Gt_GtE", "", "> -> >="),
        ("rows.len() > 0", ">", f"{COMPARISON}Gt_GtE", "", "> -> >="),
        ("a < len(rows) > 0", "<", f"{COMPARISON}Lt_LtE", "", "< -> <="),  # a chain of two
        # a length against something else, and a zero against something else
        ("b < len(rows)", "<", f"{COMPARISON}Lt_LtE", "", "< -> <="),
        ("0 < b", "<", f"{COMPARISON}Lt_Gt", "", "< -> >"),
        ("0 < len(rows)", "0", NUMBER, "+1", "0 -> 1"),
        # a length and a zero that are not compared
        ("len(rows) + 0", "0", NUMBER, "-1", "0 -> -1"),
    ],
)
def test_any_other_comparison_keeps_its_mutant(
    comparison: str, target: str, operator: str, offset: str, change: str
) -> None:
    assert run(f"    n = {comparison}\n", target, operator, offset) == [change]


def test_the_condition_of_a_while_is_not_made_not_equal() -> None:
    """What the appendix says of the condition of a ``for``: it is usually the same program."""
    loop = "    while a < b:\n        a = a + 1\n"

    assert run(loop, "<", f"{COMPARISON}Lt_NotEq") == []
    assert run(loop, "<", f"{COMPARISON}Lt_LtE") == ["< -> <="]
    assert run(loop.replace("<", ">"), ">", f"{COMPARISON}Gt_NotEq") == ["> -> !="]
    # only the condition itself, and only of a loop
    assert run("    if a < b:\n        a = a + 1\n", "<", f"{COMPARISON}Lt_NotEq") == ["< -> !="]
    nested = "    while key and a < b:\n        a = a + 1\n"
    assert run(nested, "<", f"{COMPARISON}Lt_NotEq") == ["< -> !="]


def test_makeable_lines_are_a_waiting_mutant_of_a_family_in_any_code_and_no_other_file() -> None:
    source = HEAD + "    n = a + b\n    log.info(a - b)\n" + TAIL
    waits = can(source, "+")
    arid = can(source, "-", f"{BINARY}Sub_Add")

    assert makeable([waits, arid], source, PATH) == frozenset({2, 3})
    # a file whose name comes after the one asked about, and one whose name comes before
    assert makeable([dataclasses.replace(waits, file="other.py")], source, PATH) == frozenset()
    assert makeable([dataclasses.replace(waits, file="a.py")], source, PATH) == frozenset()


@pytest.mark.parametrize("status", [MutantStatus.SURVIVED, MutantStatus.KILLED])
def test_a_mutant_that_already_ran_is_no_makeable_line(status: MutantStatus) -> None:
    source = HEAD + "    n = a + b\n" + TAIL
    ran = dataclasses.replace(can(source, "+"), status=status)

    assert makeable([ran], source, PATH) == frozenset()


def test_a_mutant_of_no_family_is_no_makeable_line() -> None:
    source = HEAD + "    n = a + b\n" + TAIL

    assert makeable([can(source, "+", "someone/Else")], source, PATH) == frozenset()
