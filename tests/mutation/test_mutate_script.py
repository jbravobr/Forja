"""The mutation gate's own script: the lines of the change, the mutants the method chooses among
the ones cosmic-ray lists, which tests judge each one, and what the run says."""

import asyncio
import dataclasses
import importlib.util
import os
import subprocess
import sys
from collections.abc import Iterator
from pathlib import Path
from types import ModuleType
from typing import Any

import pytest

from forja.core.reports import MutantStatus, ToolMutant
from forja.languages.python.cosmic_ray import find_cosmic_ray
from forja.mutation.executor import BaselineFailed, TestVerdict
from forja.mutation.model import Site
from forja.toolchain.resolve import with_installed_tools
from tests.core.process.support import LOWEST_PRIORITY, OWN_PRIORITY
from tests.mutation.test_tool import at

SCRIPT = Path(__file__).resolve().parents[2] / "scripts" / "mutate.py"


@pytest.fixture(scope="module")
def mutate() -> Iterator[ModuleType]:
    spec = importlib.util.spec_from_file_location("forja_mutate_script", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    try:
        spec.loader.exec_module(module)
        yield module
    finally:
        sys.modules.pop(spec.name, None)


@pytest.fixture(autouse=True)
def the_test_process_keeps_its_priority(mutate: Any, monkeypatch: Any) -> None:
    """``main`` lowers the priority of the process it runs in, and here that is the test run."""
    monkeypatch.setattr(mutate, "yield_the_machine", lambda: None)


# -- the rest of the machine comes first -----------------------------------------------------------


def test_the_script_and_what_it_starts_run_at_the_lowest_priority_of_the_system() -> None:
    code = (
        "import importlib.util, subprocess, sys\n"
        f"spec = importlib.util.spec_from_file_location('forja_mutate_script', {str(SCRIPT)!r})\n"
        "module = importlib.util.module_from_spec(spec)\n"
        "sys.modules[spec.name] = module\n"
        "spec.loader.exec_module(module)\n"
        "module.yield_the_machine()\n"
        f"exec({OWN_PRIORITY!r})\n"
        f"child = subprocess.run([sys.executable, '-c', {OWN_PRIORITY!r}], capture_output=True)\n"
        "print(child.stdout.decode().strip())\n"
    )

    ran = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, check=False)

    assert ran.stdout.split() == [str(LOWEST_PRIORITY), str(LOWEST_PRIORITY)], ran.stderr


def test_the_run_yields_the_machine_before_it_starts_anything(
    mutate: Any, monkeypatch: Any
) -> None:
    order: list[str] = []

    def canary(python: Path) -> bool:
        order.append("canary")
        return False

    def changed(base: str, only: list[str]) -> dict[str, frozenset[int]]:
        order.append("lines")
        return {"src/calc.py": frozenset({1})}

    monkeypatch.setattr(mutate, "yield_the_machine", lambda: order.append("yield"))
    monkeypatch.setattr(mutate.cosmic_ray, "find_cosmic_ray", lambda environ: Path("python"))
    monkeypatch.setattr(mutate, "changed_lines", changed)
    monkeypatch.setattr(mutate, "canary", canary)
    monkeypatch.setattr(sys, "argv", ["mutate.py", "src/calc.py"])

    assert mutate.main() == 4
    assert order == ["yield", "lines", "canary"]


# -- the command line ------------------------------------------------------------------------------


def test_the_change_is_the_one_since_head_unless_another_commit_is_named(mutate: Any) -> None:
    asked = mutate.parse_args([])
    assert (asked.base, asked.files, asked.seed) == ("HEAD", [], "")
    asked = mutate.parse_args(["--base", "main", "--seed", "5f2a", "src/a.py", "src/b.py"])
    assert (asked.base, asked.files, asked.seed) == ("main", ["src/a.py", "src/b.py"], "5f2a")
    # there is no run of every mutant of a file, nor of the ones a run before left alive
    for gone in ("--all", "--mutate-all", "--since-last-run"):
        with pytest.raises(SystemExit):
            mutate.parse_args([gone])


def test_the_ceiling_of_runs_at_once_is_one_for_each_processor_unless_another_is_asked_for(
    mutate: Any, monkeypatch: Any
) -> None:
    assert mutate.parse_args(["--max-workers", "3", "a.py"]).max_workers == 3
    monkeypatch.setattr(mutate.os, "cpu_count", lambda: 32)
    assert mutate.parse_args([]).max_workers == 32
    monkeypatch.setattr(mutate.os, "cpu_count", lambda: 2)
    assert mutate.parse_args([]).max_workers == 2
    monkeypatch.setattr(mutate.os, "cpu_count", lambda: None)
    assert mutate.parse_args([]).max_workers == 1
    with pytest.raises(SystemExit):
        mutate.parse_args(["--workers", "3"])


# -- the test files dealt into runs that go at the same time ---------------------------------------


def test_the_test_files_are_dealt_into_hands_and_none_is_left_out(mutate: Any) -> None:
    files = [f"tests/test_{n}.py" for n in range(7)]

    hands = mutate.shards(files, 3)

    assert hands == [
        ["tests/test_0.py", "tests/test_3.py", "tests/test_6.py"],
        ["tests/test_1.py", "tests/test_4.py"],
        ["tests/test_2.py", "tests/test_5.py"],
    ]
    assert sorted(file for hand in hands for file in hand) == sorted(files)


def test_each_hand_is_run_in_the_order_of_the_names_whatever_order_the_files_came_in(
    mutate: Any,
) -> None:
    by_size = ["tests/z.py", "tests/core/b.py", "tests/a.py", "tests/core/a.py", "tests/m.py"]

    assert mutate.shards(by_size, 2) == [
        ["tests/a.py", "tests/m.py", "tests/z.py"],
        ["tests/core/a.py", "tests/core/b.py"],
    ]


def test_fewer_files_than_runs_leave_no_empty_hand_and_a_count_of_zero_is_one_run(
    mutate: Any,
) -> None:
    assert mutate.shards(["a", "b"], 8) == [["a"], ["b"]]
    assert mutate.shards(["a", "b"], 0) == [["a", "b"]]
    assert mutate.shards([], 4) == []


def test_every_test_file_of_the_project_is_found_once(mutate: Any) -> None:
    found = mutate.all_test_files()

    assert "tests/mutation/test_mutate_script.py" in found
    assert len(found) == len(set(found))
    assert all(Path(name).name.startswith("test_") for name in found)
    assert "tests/conftest.py" not in found


# -- the tests of a line ---------------------------------------------------------------------------


def test_each_line_gets_the_test_files_that_ran_it(mutate: Any, monkeypatch: Any) -> None:
    monkeypatch.setattr(mutate, "test_file", lambda context: context or None)
    files = [
        (
            "src\\forja\\nowhere.py",
            {3: ["tests/a.py", ""], 4: ["tests/a.py", "tests/b.py"], 9: [""]},
        )
    ]

    by_line = mutate.tests_by_line(files)

    assert by_line == {
        "src/forja/nowhere.py": {3: {"tests/a.py"}, 4: {"tests/a.py", "tests/b.py"}, 9: set()}
    }


def test_the_tests_of_each_line_are_read_from_the_coverage_data_for_the_files_of_the_project(
    mutate: Any, tmp_path: Path
) -> None:
    from coverage import CoverageData  # noqa: PLC0415

    inside, later = mutate.ROOT / "src" / "forja" / "nowhere.py", mutate.ROOT / "src" / "z.py"
    outside = tmp_path / "elsewhere.py"
    data = CoverageData(str(tmp_path / ".coverage"))
    data.set_context("tests.a.test_x")
    data.add_lines({str(later): [1], str(inside): [3, 4], str(outside): [1]})
    data.set_context("tests.b.test_y")
    data.add_lines({str(inside): [4]})
    data.write()

    found = list(mutate.recorded_contexts(tmp_path / ".coverage"))

    assert [name for name, _ in found] == ["src/forja/nowhere.py", "src/z.py"]
    lines = found[0][1]
    assert lines[3] == ["tests.a.test_x"]
    assert sorted(lines[4]) == ["tests.a.test_x", "tests.b.test_y"]


def test_the_other_lines_of_a_statement_take_the_tests_of_its_first(
    mutate: Any, monkeypatch: Any, tmp_path: Path
) -> None:
    source = tmp_path / "m.py"
    source.write_text("x = f(\n    1,\n    2,\n)\ny = 3\n", encoding="utf-8")
    monkeypatch.setattr(mutate, "test_file", lambda context: context or None)

    by_line = mutate.tests_by_line([(str(source), {1: ["tests/a.py"], 5: []})])

    lines = by_line[source.as_posix()]
    assert lines[1] == lines[2] == lines[3] == lines[4] == {"tests/a.py"}
    assert lines[5] == set()


def test_a_mutant_is_judged_by_the_tests_of_its_line_in_the_order_of_the_whole_file(
    mutate: Any,
) -> None:
    everything = ["tests/test_m.py", "tests/a.py", "tests/b.py"]
    by_line = {"src/m.py": {4: {"tests/b.py", "tests/test_m.py"}, 9: set()}}

    assert mutate.tests_of_line(by_line, "src/m.py", 4, everything) == [
        "tests/test_m.py",
        "tests/b.py",
    ]


def test_a_line_no_test_is_named_for_keeps_every_test_of_the_file(mutate: Any) -> None:
    everything = ["tests/a.py", "tests/b.py"]
    by_line: dict[str, dict[int, set[str]]] = {"src/m.py": {9: set()}}

    assert mutate.tests_of_line(by_line, "src/m.py", 9, everything) == everything  # import time
    assert mutate.tests_of_line(by_line, "src/m.py", 77, everything) == everything
    assert mutate.tests_of_line(by_line, "src/other.py", 1, everything) == everything


# -- a run is one process; the unchanged copy of the whole run is spread over several --------------


def started_by(mutate: Any, monkeypatch: Any, runner: Any, root: Path) -> list[str]:
    """The command ``runner`` starts for a run in ``root``."""
    commands: list[list[str]] = []

    class Done:
        pid = 0

        async def wait(self) -> int:
            return 0

    async def start(*command: str, **options: object) -> Done:
        commands.append(list(command))
        return Done()

    monkeypatch.setattr(mutate.asyncio, "create_subprocess_exec", start)
    assert asyncio.run(runner(root, 20.0)) is TestVerdict.PASSED
    (command,) = commands
    return command


def test_a_run_is_one_process_given_its_tests_and_stopped_at_the_first_failure(
    mutate: Any, monkeypatch: Any, tmp_path: Path
) -> None:
    runner = mutate.PytestRunner(["tests/a.py", "tests/b.py"], ["--deselect", "tests/a.py::t"])

    command = started_by(mutate, monkeypatch, runner, tmp_path)

    assert command[-4:] == ["--deselect", "tests/a.py::t", "tests/a.py", "tests/b.py"]
    assert "-x" in command and "-n0" in command


def test_the_run_of_the_whole_command_is_spread_over_the_processes_asked_for(
    mutate: Any, monkeypatch: Any, tmp_path: Path
) -> None:
    command = started_by(mutate, monkeypatch, mutate.PytestRunner(["tests/a.py"], [], 3), tmp_path)

    assert "-n3" in command and "-n0" not in command
    assert mutate.PytestRunner(["tests/a.py"], [], 0).processes == 1


# -- one run on the unchanged copy, whatever the number of source files ----------------------------


def test_a_mutant_is_given_ten_times_what_one_process_would_take_on_the_unchanged_copy(
    mutate: Any, monkeypatch: Any, tmp_path: Path
) -> None:
    measured: list[tuple[Path, Path, list[str], list[str], int]] = []

    async def baseline(worktree: Path, copy: Path, runner: Any) -> float:
        measured.append((worktree, copy.parent, runner.tests, runner.deselect, runner.processes))
        assert copy.parent.is_dir() and not copy.exists()
        return 5.0

    monkeypatch.setattr(mutate, "ROOT", tmp_path)
    monkeypatch.setattr(mutate, "baseline", baseline)
    monkeypatch.setattr(mutate, "deselected", lambda: ["--deselect", "x"])

    # five seconds over four processes: one alone takes up to twenty, and ten times that is given
    assert mutate.time_limit(["tests/a.py", "tests/b.py"], 4) == 200.0
    ((worktree, scratch, tests, deselect, processes),) = measured
    assert (worktree, tests, deselect, processes) == (
        tmp_path,
        ["tests/a.py", "tests/b.py"],
        ["--deselect", "x"],
        4,
    )
    assert not scratch.exists()  # the copy is gone with the run
    assert mutate.time_limit(["tests/a.py"], 1) == 50.0
    assert mutate.time_limit(["tests/a.py"], 0) == 50.0


def test_however_fast_the_unchanged_copy_a_mutant_is_given_two_seconds(
    mutate: Any, monkeypatch: Any, tmp_path: Path
) -> None:
    async def baseline(worktree: Path, copy: Path, runner: Any) -> float:
        return 0.01

    monkeypatch.setattr(mutate, "ROOT", tmp_path)
    monkeypatch.setattr(mutate, "baseline", baseline)
    monkeypatch.setattr(mutate, "deselected", lambda: [])

    assert mutate.time_limit(["tests/a.py"], 1) == 2.0


# -- a test out of time is a run out of time, not a failed test ------------------------------------


@pytest.mark.parametrize(
    ("said", "code", "verdict"),
    [
        (b"....\r\n+++++++++ Timeout +++++++++\r\nstack of the thread\r\n", 1, "TIMED_OUT"),
        (b"+++++++++ Timeout +++++++++\n", 1, "TIMED_OUT"),
        (b"E   assert 'Timeout' in said\n1 failed\n", 1, "FAILED"),
        (b"1 failed\n", 1, "FAILED"),
        (b"error while collecting\n", 2, "FAILED"),
        (b"1 passed\n", 0, "PASSED"),
    ],
)
def test_the_line_pytest_writes_for_a_test_out_of_time_makes_the_run_one_out_of_time(
    mutate: Any, monkeypatch: Any, tmp_path: Path, said: bytes, code: int, verdict: str
) -> None:
    commands: list[list[str]] = []

    class Done:
        pid = 0

        async def wait(self) -> int:
            return code

    async def start(*command: str, **options: Any) -> Done:
        commands.append(list(command))
        options["stdout"].write(said)
        return Done()

    monkeypatch.setattr(mutate.asyncio, "create_subprocess_exec", start)
    runner = mutate.PytestRunner(["tests/a.py"], [])

    assert asyncio.run(runner(tmp_path, 20.0)) is TestVerdict[verdict]
    assert f"--timeout={mutate.TEST_TIMEOUT}" in commands[0]
    assert "--timeout-method=thread" in commands[0]


# -- the lines of the change -----------------------------------------------------------------------

PATCH = [
    "diff --git a/src/pkg/m.py b/src/pkg/m.py",
    "--- a/src/pkg/m.py",
    "+++ b/src/pkg/m.py",
    "@@ -1,0 +2,2 @@",
    "+x = 1",
    "+y = 2",
    "@@ -9,1 +11,1 @@",
    "-old",
    "+new",
    "diff --git a/src/pkg/notes.txt b/src/pkg/notes.txt",
    "--- a/src/pkg/notes.txt",
    "+++ b/src/pkg/notes.txt",
    "@@ -0,0 +1,1 @@",
    "+text",
]


def test_the_lines_of_the_change_are_the_added_ones_and_every_line_of_a_file_git_does_not_know(
    mutate: Any, monkeypatch: Any, tmp_path: Path
) -> None:
    texts = {
        "m.py": "a = 0\n" * 12,
        "new.py": "a = 1\nb = 2\n",
        "notes.txt": "t\n",
        "d.json": "1\n",
    }
    (tmp_path / "src" / "pkg").mkdir(parents=True)
    for name, text in texts.items():
        (tmp_path / "src" / "pkg" / name).write_text(text, encoding="utf-8")
    asked: list[tuple[str, ...]] = []

    def git(*arguments: str) -> list[str]:
        asked.append(arguments)
        unknown = ["src/pkg/new.py", "src/pkg/d.json", "src/pkg/missing.py"]
        return PATCH if arguments[0] == "diff" else unknown

    monkeypatch.setattr(mutate, "ROOT", tmp_path)
    monkeypatch.setattr(mutate, "git", git)

    # only Python, and only what is there
    assert mutate.changed_lines("main") == {
        "src/pkg/m.py": frozenset({2, 3, 11}),
        "src/pkg/new.py": frozenset({1, 2}),
    }
    assert asked[0][0] == "diff"
    assert "main" in asked[0] and "--unified=0" in asked[0]
    assert mutate.changed_lines("HEAD", ["src/pkg/new.py"]) == {"src/pkg/new.py": frozenset({1, 2})}
    assert mutate.changed_lines("HEAD", ["src/pkg/other.py"]) == {}


def test_git_says_its_lines_and_a_command_of_it_that_fails_ends_the_run(mutate: Any) -> None:
    assert mutate.git("--version")[0].startswith("git version")
    with pytest.raises(SystemExit) as stop:
        mutate.git("no-such-command")
    assert stop.value.code == 2


def test_the_lines_a_test_runs_and_the_ones_none_runs_come_from_the_coverage_report(
    mutate: Any, monkeypatch: Any, tmp_path: Path
) -> None:
    root = tmp_path / "project"
    root.mkdir()
    elsewhere = tmp_path / "elsewhere.py"
    lcov = tmp_path / "lcov.info"
    lcov.write_text(
        "SF:src/m.py\nDA:1,3\nDA:2,0\nDA:5,1\nLF:3\nLH:2\nend_of_record\n"
        f"SF:{elsewhere}\nDA:1,1\nLF:1\nLH:1\nend_of_record\n",
        encoding="utf-8",
    )
    monkeypatch.setattr(mutate, "ROOT", root)
    monkeypatch.setattr(mutate, "LCOV", lcov)

    assert mutate.covered_lines() == {"src/m.py": frozenset({1, 5})}
    assert mutate.missed_lines() == {"src/m.py": frozenset({2})}


# -- the function of a mutant, for the suppressions ------------------------------------------------

SHAPES = (
    "import os\n"
    "\n"
    "LIMIT = 3\n"
    "\n"
    "class C:\n"
    "    size = 1 + 1\n"
    "\n"
    "    def outer(self, a):\n"
    "        def inner(b):\n"
    "            return b + 1\n"
    "        return a - 1\n"
    "\n"
    "async def later(a):\n"
    "    return a\n"
)


def test_a_mutant_is_named_by_the_classes_and_functions_around_it_or_by_the_module(
    mutate: Any,
) -> None:
    assert mutate.function_at(SHAPES, 10) == "C.outer.inner"
    assert mutate.function_at(SHAPES, 11) == "C.outer"
    assert mutate.function_at(SHAPES, 8) == "C.outer"
    assert mutate.function_at(SHAPES, 14) == "later"
    assert mutate.function_at(SHAPES, 3) == mutate.MODULE == "<module>"
    assert mutate.function_at(SHAPES, 6) == mutate.MODULE  # in a class, and in no function


# -- the method chooses among the mutants cosmic-ray lists -----------------------------------------

SOURCE = "def f(a, b):\n    n = a + b\n    m = a - b\n    return n * m\n"
BINARY = "core/ReplaceBinaryOperator_"
KILLED, SURVIVED, PENDING = MutantStatus.KILLED, MutantStatus.SURVIVED, MutantStatus.PENDING


def listed(target: str, operator: str, name: str, status: MutantStatus = PENDING) -> ToolMutant:
    """The mutant cosmic-ray lists for the first ``target`` of ``SOURCE``, by its name."""
    found = at(SOURCE, target, f"{BINARY}{operator}", "", status=status, path="src/m.py")
    return dataclasses.replace(found, id=name)


LISTED = [
    listed("+", "Add_Sub", "plus"),
    listed("-", "Sub_Add", "minus"),
    listed("*", "Mul_Div", "x"),
]
EVERY = ["tests/test_m.py", "tests/a.py", "tests/b.py"]


@pytest.fixture
def project(mutate: Any, monkeypatch: Any, tmp_path: Path) -> Path:
    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "m.py").write_text(SOURCE, encoding="utf-8")
    monkeypatch.setattr(mutate, "ROOT", tmp_path)
    return tmp_path


def test_a_mutant_is_chosen_on_a_changed_line_a_test_runs_with_the_tests_of_that_line(
    mutate: Any, project: Path
) -> None:
    lines = {"src/m.py": frozenset({2, 3})}  # not the line 4
    covered = {"src/m.py": frozenset({1, 2, 4})}  # no test runs the line 3
    by_line = {"src/m.py": {2: {"tests/b.py", "tests/test_m.py"}}}

    (pick,) = mutate.choose(LISTED, lines, covered, {"src/m.py": EVERY}, by_line, "seed")

    assert (pick.name, pick.file, pick.function) == ("plus", "src/m.py", "f")
    assert (pick.site.line, pick.site.description) == (2, "+ -> -")
    assert pick.tests == ("tests/test_m.py", "tests/b.py")
    assert pick.every == tuple(EVERY)


def test_a_line_no_test_is_named_for_is_judged_by_every_test_of_its_file(
    mutate: Any, project: Path
) -> None:
    every = frozenset({2, 3, 4})

    picks = mutate.choose(
        LISTED, {"src/m.py": every}, {"src/m.py": every}, {"src/m.py": EVERY}, {}, "s"
    )

    assert sorted(pick.name for pick in picks) == ["minus", "plus", "x"]
    assert all(pick.tests == pick.every == tuple(EVERY) for pick in picks)


def test_a_source_file_no_test_runs_gets_no_mutant(mutate: Any, project: Path) -> None:
    every = frozenset({2, 3, 4})

    assert mutate.choose(LISTED, {"src/m.py": every}, {"src/m.py": every}, {}, {}, "seed") == []
    assert mutate.choose(LISTED, {"src/m.py": every}, {}, {"src/m.py": EVERY}, {}, "seed") == []


# -- who judges each mutant ------------------------------------------------------------------------


def pick(mutate: Any, name: str, tests: list[str], line: int = 2, change: str = "+-") -> Any:
    site = Site(line, 0, 1, change[0], change[1], "arithmetic", "")
    return mutate.Pick(name, "src/m.py", site, "f", tuple(tests), tuple(EVERY))


def test_the_mutants_the_same_tests_judge_go_together_the_longest_lists_of_tests_first(
    mutate: Any,
) -> None:
    picks = [
        pick(mutate, "a", ["tests/a.py"]),
        pick(mutate, "b", ["tests/b.py", "tests/a.py"]),
        pick(mutate, "c", ["tests/a.py"]),
    ]

    assert mutate._together(picks, whole=False) == [  # noqa: SLF001
        (("tests/b.py", "tests/a.py"), ["b"]),
        (("tests/a.py",), ["a", "c"]),
    ]
    assert mutate._together(picks, whole=True) == [(tuple(EVERY), ["a", "b", "c"])]  # noqa: SLF001


def test_a_mutant_is_first_judged_by_the_tests_of_its_line_and_then_by_every_test_of_the_file(
    mutate: Any, monkeypatch: Any, tmp_path: Path
) -> None:
    runs: list[tuple[Path, tuple[str, ...], tuple[str, ...], float, list[str]]] = []
    by_line = {"a": KILLED, "b": SURVIVED, "c": SURVIVED, "d": SURVIVED}
    by_all = {"b": KILLED, "c": SURVIVED}

    def run_mutants(
        python: Path,
        session: Path,
        copy: Path,
        names: list[str],
        limit: float,
        tests: tuple[str, ...],
        deselect: list[str],
    ) -> dict[str, MutantStatus]:
        runs.append((copy, tuple(sorted(names)), tuple(tests), limit, deselect))
        again = tuple(tests) == tuple(EVERY) and "d" not in names
        return {name: (by_all if again else by_line)[name] for name in names}

    monkeypatch.setattr(mutate, "run_mutants", run_mutants)
    monkeypatch.setattr(mutate, "deselected", lambda: ["--deselect", "x"])
    copies = [tmp_path / "copy-0", tmp_path / "copy-1"]
    picks = [
        pick(mutate, "a", ["tests/a.py"]),
        pick(mutate, "b", ["tests/a.py"]),
        pick(mutate, "c", ["tests/b.py"]),
        pick(mutate, "d", EVERY),  # every test of the file runs its line: one run says it all
    ]

    verdicts, twice = mutate.judge(Path("python"), tmp_path / "session", copies, picks, 30.0)

    assert verdicts == {"a": KILLED, "b": KILLED, "c": SURVIVED, "d": SURVIVED}
    assert twice == {"b", "c"}
    assert sorted((names, tests) for _, names, tests, _, _ in runs) == [
        (("a", "b"), ("tests/a.py",)),
        (("b", "c"), tuple(EVERY)),
        (("c",), ("tests/b.py",)),
        (("d",), tuple(EVERY)),
    ]
    assert {copy for copy, *_ in runs} <= set(copies)
    assert {(limit, tuple(deselect)) for *_, limit, deselect in runs} == {
        (30.0, ("--deselect", "x"))
    }


# -- cosmic-ray runs the mutants -------------------------------------------------------------------


def test_cosmic_ray_is_told_the_mutants_the_limit_and_the_tests_and_its_report_gives_the_verdicts(
    mutate: Any, monkeypatch: Any, tmp_path: Path
) -> None:
    started: list[tuple[list[str], Path]] = []
    reported = (
        listed("+", "Add_Sub", "plus", KILLED),
        listed("-", "Sub_Add", "minus", SURVIVED),
        listed("*", "Mul_Div", "not asked for", SURVIVED),
    )

    def cosmic_ray(argv: tuple[str, ...], copy: Path) -> tuple[ToolMutant, ...]:
        started.append((list(argv), copy))
        return reported

    monkeypatch.setattr(mutate, "_cosmic_ray", cosmic_ray)
    session = tmp_path / "cosmic-ray.sqlite"

    verdicts = mutate.run_mutants(
        Path("python"),
        session,
        tmp_path,
        ["plus", "minus"],
        12.5,
        ["tests/a.py"],
        ["--deselect", "x"],
    )

    assert verdicts == {"plus": KILLED, "minus": SURVIVED}
    ((argv, copy),) = started
    assert copy == tmp_path
    assert str(session) in argv and "12.500" in argv
    assert {"--mutant=plus", "--mutant=minus"} <= set(argv)
    command = argv[argv.index("--") + 1 :]
    assert command == mutate.pytest_command(["tests/a.py"], ["--deselect", "x"])
    assert "-x" in command and "-n0" in command  # one process, stopped at the first failure


def test_a_mutant_that_comes_back_with_no_verdict_leaves_the_run_without_one(
    mutate: Any, monkeypatch: Any, tmp_path: Path
) -> None:
    reported = (listed("+", "Add_Sub", "plus", KILLED), listed("-", "Sub_Add", "minus", PENDING))
    monkeypatch.setattr(mutate, "_cosmic_ray", lambda argv, copy: reported)

    with pytest.raises(mutate.Broken, match="no verdict on 2 of the 3"):
        mutate.run_mutants(Path("p"), tmp_path / "s", tmp_path, ["plus", "minus", "x"], 2.0, [], [])


def test_a_step_of_cosmic_ray_that_cannot_start_or_fails_or_leaves_no_report_is_no_verdict(
    mutate: Any, monkeypatch: Any, tmp_path: Path
) -> None:
    environments: list[dict[str, str]] = []
    ends: list[Any] = [OSError("no such program"), 3, 0]

    def run(argv: object, **options: Any) -> subprocess.CompletedProcess[str]:
        environments.append(options["env"])
        end = ends.pop(0)
        if isinstance(end, OSError):
            raise end
        return subprocess.CompletedProcess([], end, "first\nlast line said", "")

    monkeypatch.setattr(mutate.subprocess, "run", run)

    with pytest.raises(mutate.Broken, match="cannot run"):
        mutate._cosmic_ray(("python",), tmp_path)  # noqa: SLF001
    with pytest.raises(mutate.Broken, match="ended with 3") as failed:
        mutate._cosmic_ray(("python",), tmp_path)  # noqa: SLF001
    assert "last line said" in str(failed.value)
    with pytest.raises(mutate.Broken, match="report of cosmic-ray cannot be read"):
        mutate._cosmic_ray(("python",), tmp_path)  # noqa: SLF001
    # the tests of a mutant import the source of the copy, and write no bytecode over it
    assert environments[0]["PYTHONPATH"] == str(tmp_path / "src")
    assert environments[0]["PYTHONDONTWRITEBYTECODE"] == "1"


# -- what the run says -----------------------------------------------------------------------------


def test_the_run_says_each_mutant_that_lives_and_each_changed_line_no_test_runs(
    mutate: Any, monkeypatch: Any, capsys: Any
) -> None:
    approved = [{"file": "src/m.py", "function": "f", "change": "+ -> -", "reason": "equivalent"}]
    monkeypatch.setattr(mutate, "suppressions", lambda: approved)
    picks = [
        pick(mutate, "quiet", EVERY, line=2, change="+-"),
        pick(mutate, "loud", EVERY, line=5, change="-+"),
        pick(mutate, "dead", EVERY, line=7, change="*/"),
    ]
    verdicts = {"quiet": SURVIVED, "loud": SURVIVED, "dead": KILLED}
    lines = {
        "src/m.py": frozenset({2, 5, 7, 9, 10, 12}),
        "src/lost.py": frozenset({1, 4, 5}),
        "src/words.py": frozenset({1}),
    }
    missed = {"src/m.py": frozenset({9, 10, 12, 40})}
    blind = {"src/lost.py": frozenset({4, 5})}

    counted = mutate.report(lines, {"src/m.py": EVERY}, missed, blind, picks, verdicts)

    # the mutant that lives and the file no test runs; the three changed lines of code with no test
    assert counted == (2, 3)
    said = capsys.readouterr().out
    assert "SURVIVED src/m.py:5 - -> +  [f]" in said
    assert "src/m.py:2" not in said and "src/m.py:7" not in said
    assert "src/lost.py: no test runs it, so no mutant can be judged (line(s) 4-5)" in said
    assert "src/words.py: no test runs it, and its changed lines have nothing to mutate" in said
    assert "src/m.py: no test runs the changed line(s) 9-10, 12 (no mutant)" in said
    assert "src/m.py: 6 changed line(s), 3 mutant(s)" in said


class Scene:
    """``mutate.mutate`` with everything it starts made up: what was listed, what was chosen and
    what the tests said."""

    def __init__(self, mutate: Any, monkeypatch: Any, picks: list[Any], verdicts: Any) -> None:
        self.mutate = mutate
        self.copies: list[str] = []
        self.listed: list[list[str]] = []
        self.judged: list[tuple[list[str], float]] = []
        self.limits: list[tuple[list[str], int]] = []
        self.unchanged_copy_fails = False
        self.blind: dict[str, frozenset[int]] = {}

        def copy_of(root: Path, target: Path) -> None:
            self.copies.append(target.name)

        def list_mutants(python: Path, session: Path, copy: Path, files: list[str]) -> tuple[()]:
            self.listed.append(list(files))
            return ()

        def time_limit(tests: list[str], workers: int) -> float:
            self.limits.append((tests, workers))
            if self.unchanged_copy_fails:
                raise BaselineFailed("a test fails")
            return 30.0

        def judge(
            python: Path, session: Path, copies: list[Path], chosen: Any, limit: float
        ) -> Any:
            self.judged.append(([copy.name for copy in copies], limit))
            return verdicts, frozenset()

        monkeypatch.setattr(mutate, "copy_of", copy_of)
        monkeypatch.setattr(mutate, "list_mutants", list_mutants)
        monkeypatch.setattr(mutate, "choose", lambda *asked: picks)
        monkeypatch.setattr(mutate, "unseen", lambda *asked: self.blind)
        monkeypatch.setattr(mutate, "time_limit", time_limit)
        monkeypatch.setattr(mutate, "judge", judge)
        monkeypatch.setattr(mutate, "covered_lines", lambda: {})
        monkeypatch.setattr(mutate, "missed_lines", lambda: {})
        monkeypatch.setattr(mutate, "suppressions", lambda: [])

    def run(self, lines: dict[str, frozenset[int]], workers: int = 4) -> int:
        tests_of = {"src/m.py": EVERY}
        return int(self.mutate.mutate(Path("python"), lines, tests_of, {}, "seed", workers))


CHANGE = {"src/m.py": frozenset({2, 3})}


def test_a_run_whose_mutants_all_die_ends_with_zero_and_one_that_lets_one_live_with_three(
    mutate: Any, monkeypatch: Any, capsys: Any
) -> None:
    picks = [pick(mutate, "a", ["tests/a.py"]), pick(mutate, "b", ["tests/b.py"], line=3)]

    killed = Scene(mutate, monkeypatch, picks, {"a": KILLED, "b": KILLED})
    assert killed.run(CHANGE) == 0
    assert "mutation: all mutants killed or suppressed" in capsys.readouterr().out
    # the tests of every source file with a mutant, once, in the order of the names
    assert killed.limits == [(sorted(EVERY), 4)]
    assert killed.listed == [["src/m.py"]]
    # two runs of cosmic-ray, so two copies, though four were allowed
    assert killed.copies == ["copy-0", "copy-1"]
    assert killed.judged == [(["copy-0", "copy-1"], 30.0)]

    alive = Scene(mutate, monkeypatch, picks, {"a": KILLED, "b": SURVIVED})
    assert alive.run(CHANGE, workers=1) == 3
    assert "mutation: 1 survived" in capsys.readouterr().out
    assert alive.copies == ["copy-0"]


def test_with_no_mutant_chosen_no_test_runs_and_the_run_ends_with_zero(
    mutate: Any, monkeypatch: Any
) -> None:
    scene = Scene(mutate, monkeypatch, [], {})

    assert scene.run(CHANGE) == 0
    assert scene.limits == [] and scene.judged == []


def test_tests_that_fail_on_the_unchanged_copy_end_the_run_before_any_mutant(
    mutate: Any, monkeypatch: Any, capsys: Any
) -> None:
    scene = Scene(mutate, monkeypatch, [pick(mutate, "a", ["tests/a.py"])], {"a": KILLED})
    scene.unchanged_copy_fails = True

    assert scene.run(CHANGE) == 2
    assert scene.judged == []
    assert "the tests fail before any mutation" in capsys.readouterr().out


def test_a_changed_file_no_test_runs_fails_the_run_when_a_mutant_could_be_made_on_its_lines(
    mutate: Any, monkeypatch: Any, capsys: Any
) -> None:
    change = {"src/lost.py": frozenset({1, 2})}

    only_words = Scene(mutate, monkeypatch, [], {})
    assert only_words.run(change) == 0
    assert only_words.listed == [["src/lost.py"]]  # cosmic-ray is asked what it can make there
    assert "nothing to mutate" in capsys.readouterr().out

    code = Scene(mutate, monkeypatch, [], {})
    code.blind = {"src/lost.py": frozenset({2})}
    assert code.run(change) == 3
    assert "src/lost.py: no test runs it, so no mutant can be judged" in capsys.readouterr().out


def test_the_lines_of_a_file_no_test_runs_that_count_are_the_ones_a_mutant_can_be_made_on(
    mutate: Any, project: Path
) -> None:
    (project / "src" / "words.py").write_text('"""Only words."""\n', encoding="utf-8")
    lines = {"src/m.py": frozenset({1, 2, 3}), "src/words.py": frozenset({1})}

    # the line of the ``def`` has nothing to change; the line 4 has, and was not changed
    assert mutate.unseen(LISTED, lines, {}) == {"src/m.py": frozenset({2, 3})}
    assert mutate.unseen(LISTED, lines, {"src/m.py": EVERY}) == {}


def started(mutate: Any, monkeypatch: Any, *options: str, python: Path | None = Path("py")) -> Any:
    """``main`` with the canary passed and the coverage made up; what ``mutate.mutate`` got."""
    got: list[tuple[Any, ...]] = []

    def run(*asked: Any) -> int:
        got.append(asked)
        return 0

    monkeypatch.setattr(mutate.cosmic_ray, "find_cosmic_ray", lambda environ: python)
    monkeypatch.setattr(mutate, "canary", lambda found: True)
    monkeypatch.setattr(mutate, "record_coverage", lambda reuse, workers: ({"t": ["x"]}, {}))
    monkeypatch.setattr(mutate, "mutate", run)
    monkeypatch.setattr(sys, "argv", ["mutate.py", *options])
    return got


def test_without_the_cosmic_ray_of_the_forja_the_run_ends_with_two_before_anything_else(
    mutate: Any, monkeypatch: Any, capsys: Any
) -> None:
    got = started(mutate, monkeypatch, python=None)
    monkeypatch.setattr(mutate, "changed_lines", lambda base, only: pytest.fail("not reached"))

    assert mutate.main() == 2
    assert got == []
    assert "cosmic-ray is not installed (forja instalar)" in capsys.readouterr().out


def test_with_no_line_changed_there_is_nothing_to_mutate(
    mutate: Any, monkeypatch: Any, capsys: Any
) -> None:
    got = started(mutate, monkeypatch, "--base", "main", "src/a.py")
    asked: list[tuple[str, list[str]]] = []

    def changed(base: str, only: list[str]) -> dict[str, frozenset[int]]:
        asked.append((base, only))
        return {}

    monkeypatch.setattr(mutate, "changed_lines", changed)

    assert mutate.main() == 0
    assert asked == [("main", ["src/a.py"])]
    assert got == []
    assert "nothing to mutate" in capsys.readouterr().out


def test_each_run_draws_with_a_new_seed_and_says_it_unless_one_is_given(
    mutate: Any, monkeypatch: Any, capsys: Any
) -> None:
    monkeypatch.setattr(mutate, "changed_lines", lambda base, only: CHANGE)

    got = started(mutate, monkeypatch, "--max-workers", "3")
    assert mutate.main() == 0
    assert mutate.main() == 0
    (first, second) = (asked[4] for asked in got)
    assert first != second and len(first) == 8
    assert f"seed: {first}" in capsys.readouterr().out
    assert got[0][1] == CHANGE and got[0][5] == 3

    got = started(mutate, monkeypatch, "--seed", "5f2a")
    assert mutate.main() == 0
    assert got[0][4] == "5f2a"


def test_a_cosmic_ray_that_breaks_in_the_middle_ends_the_run_with_two(
    mutate: Any, monkeypatch: Any, capsys: Any
) -> None:
    started(mutate, monkeypatch)
    monkeypatch.setattr(mutate, "changed_lines", lambda base, only: CHANGE)

    def broken(*asked: object) -> int:
        raise mutate.Broken("cosmic-ray ended with 1")

    monkeypatch.setattr(mutate, "mutate", broken)

    assert mutate.main() == 2
    assert "no verdict: cosmic-ray ended with 1" in capsys.readouterr().out


# -- the real cosmic-ray ---------------------------------------------------------------------------

COSMIC_RAY = find_cosmic_ray(with_installed_tools(os.environ))
needs_cosmic_ray = pytest.mark.skipif(
    COSMIC_RAY is None, reason="the cosmic-ray of the Forja is not installed"
)


@pytest.mark.slow
@needs_cosmic_ray
def test_the_canary_lives_with_tests_that_check_nothing_and_dies_with_tests_that_check(
    mutate: Any,
) -> None:
    assert mutate.canary(COSMIC_RAY) is True


@pytest.mark.slow
@needs_cosmic_ray
def test_a_test_command_that_fails_for_its_own_reasons_does_not_pass_the_canary(
    mutate: Any, monkeypatch: Any
) -> None:
    broken = [sys.executable, "-c", "raise SystemExit(1)"]
    monkeypatch.setattr(mutate, "pytest_command", lambda tests, deselect, processes=1: broken)

    assert mutate.canary(COSMIC_RAY) is False  # it "kills" the mutant the loose tests let live


@pytest.mark.slow
@needs_cosmic_ray
def test_a_mutant_that_never_ends_is_killed_by_the_limit_on_a_real_project(
    mutate: Any, tmp_path: Path
) -> None:
    """``count`` walks up to ``n``. With the step of 1 turned into 0 it never gets there, and with
    the step turned into 2 it goes past: the limit ends the first and the test fails the second."""
    assert COSMIC_RAY is not None
    root, session = tmp_path / "project", tmp_path / "cosmic-ray.sqlite"
    (root / "src").mkdir(parents=True)
    (root / "tests").mkdir()
    source = "def count(n):\n    i = 0\n    while i < n:\n        i += 1\n    return i\n"
    (root / "src" / "walk.py").write_text(source, encoding="utf-8")
    (root / "tests" / "test_walk.py").write_text(
        "from walk import count\n\n\ndef test_count():\n    assert count(3) == 3\n",
        encoding="utf-8",
    )

    every = mutate.list_mutants(COSMIC_RAY, session, root, ["src/walk.py"])
    steps = [m.id for m in every if m.line == 4 and m.operator.endswith("NumberReplacer")]
    assert len(steps) == 2  # one more and one less
    assert {m.status for m in every} == {PENDING}  # listed, and none run

    verdicts = mutate.run_mutants(COSMIC_RAY, session, root, steps, 5.0, ["tests/test_walk.py"], [])

    assert sorted(verdicts) == sorted(steps)
    assert not set(verdicts.values()) & mutate.ALIVE
    assert (root / "src" / "walk.py").read_text(encoding="utf-8") == source
