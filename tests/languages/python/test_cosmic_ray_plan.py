"""What the Python adapter asks of cosmic-ray in each of the two steps, where it finds it, and
what it refuses. ``test_mutation.py`` runs the real one."""

import os
import sys
from pathlib import Path

import pytest

from forja.core.adapters import (
    CommandPlan,
    LanguageCapability,
    NotSupported,
    Operation,
    OperationRequest,
)
from forja.core.reports import ReportFormat, ReportSpec
from forja.languages.python import PythonAdapter, cosmic_ray
from forja.languages.python.adapter import CONFIG_FILES

PYTHON = Path("C:/tools/cosmic-ray/8.9.0/Scripts/python.exe")
ADAPTER = PythonAdapter(python=("py",), cosmic_ray=PYTHON)
LINES = (("src/sample/mod.py", 4, 6), ("src/sample/mod.py", 9, 9), ("app.py", 1, 2))
NAMES = ("a" * 32, "b" * 32)
SCRIPTS = "Scripts" if sys.platform == "win32" else "bin"
SUFFIX = ".exe" if sys.platform == "win32" else ""


@pytest.fixture
def project(tmp_path: Path) -> Path:
    (tmp_path / "pyproject.toml").write_text('[project]\nname = "sample"\n', encoding="utf-8")
    (tmp_path / "src").mkdir()
    return tmp_path


def request(project: Path, scratch: Path, **more: object) -> OperationRequest:
    return OperationRequest(root=project, lines=LINES, scratch=scratch, **more)  # type: ignore[arg-type]


def test_cosmic_ray_is_the_tool_of_every_python_project(project: Path, tmp_path: Path) -> None:
    empty = tmp_path / "empty"
    empty.mkdir()

    # installed or not: without it nothing else runs those mutants
    assert ADAPTER.mutation_tool(project) == "cosmic-ray"
    assert PythonAdapter().mutation_tool(project) == "cosmic-ray"
    assert ADAPTER.mutation_tool(empty) is None


def test_the_adapter_offers_mutation_only_with_cosmic_ray() -> None:
    assert LanguageCapability.MUTATION in ADAPTER.capabilities
    assert LanguageCapability.MUTATION not in PythonAdapter().capabilities
    assert LanguageCapability.MUTATION not in PythonAdapter.capabilities
    # it lists the mutants and runs the ones it is told to
    assert ADAPTER.lists_mutants is True


def test_the_report_is_the_dump_of_the_session_in_the_folder_of_the_mutation() -> None:
    assert ADAPTER.report(Operation.MUTATION) == ReportSpec(
        ReportFormat.COSMIC_RAY_JSON, ".forja-mutation/cosmic-ray.jsonl"
    )
    assert PythonAdapter().report(Operation.MUTATION) == NotSupported(
        "mutation", "the Python adapter writes no such report"
    )


def test_with_no_mutant_named_cosmic_ray_lists_the_ones_of_the_files_of_the_attempt(
    project: Path, tmp_path: Path
) -> None:
    scratch = tmp_path / "scratch"

    plan = ADAPTER.plan(Operation.MUTATION, request(project, scratch))

    assert isinstance(plan, CommandPlan)
    assert plan.argv == (
        str(PYTHON),
        "-I",  # the interpreter of cosmic-ray reads nothing of the project
        str(cosmic_ray.DRIVER),
        "list",
        "--session",
        str(scratch / "cosmic-ray.sqlite"),
        "--report",
        ".forja-mutation/cosmic-ray.jsonl",
        # each file once, whatever its runs of lines
        "--module=app.py",
        "--module=src/sample/mod.py",
    )
    assert plan.cwd == project
    assert plan.config_files == CONFIG_FILES


def test_with_mutants_named_cosmic_ray_runs_those_with_the_tests_of_the_adapter(
    project: Path, tmp_path: Path
) -> None:
    scratch = tmp_path / "scratch"
    again = ADAPTER.plan(Operation.TEST, OperationRequest(root=project, rerun=True))
    assert isinstance(again, CommandPlan)

    plan = ADAPTER.plan(
        Operation.MUTATION, request(project, scratch, mutants=NAMES, timeout=12.5, workers=4)
    )

    assert isinstance(plan, CommandPlan)
    assert plan.argv == (
        str(PYTHON),
        "-I",
        str(cosmic_ray.DRIVER),
        "run",
        "--session",
        str(scratch / "cosmic-ray.sqlite"),  # the list the first step made
        "--report",
        ".forja-mutation/cosmic-ray.jsonl",
        "--timeout",
        "12.500",
        f"--mutant={NAMES[0]}",
        f"--mutant={NAMES[1]}",
        "--",
        # the tests as they run in a copy tested again and again: they stop at the first failure
        *again.argv,
    )
    assert "-x" in again.argv and again.argv[0] == "py"
    assert plan.cwd == project


def test_the_tests_of_a_mutant_import_the_copy_and_write_no_bytecode_in_it(
    project: Path, tmp_path: Path
) -> None:
    plan = ADAPTER.plan(
        Operation.MUTATION, request(project, tmp_path / "s", mutants=NAMES, timeout=2.0)
    )

    assert isinstance(plan, CommandPlan)
    # the tests inherit what cosmic-ray was started with
    assert plan.env_set["PYTHONPATH"] == str(project / "src")
    assert "PYTHONPYCACHEPREFIX" in plan.env_set


def test_without_cosmic_ray_the_mutants_cannot_be_run(project: Path, tmp_path: Path) -> None:
    answer = PythonAdapter().plan(Operation.MUTATION, request(project, tmp_path / "s"))

    assert answer == NotSupported("mutation", "cosmic-ray is not installed (forja instalar)")


def test_what_cosmic_ray_cannot_be_asked_is_refused(project: Path, tmp_path: Path) -> None:
    scratch = tmp_path / "s"

    def refused(asked: OperationRequest, reason: str) -> bool:
        return ADAPTER.plan(Operation.MUTATION, asked) == NotSupported("mutation", reason)

    assert refused(OperationRequest(root=project, scratch=scratch), "no lines to mutate")
    assert refused(request(project, scratch, incremental=True), "no incremental mutation")
    assert refused(
        OperationRequest(root=project, lines=LINES),
        "nowhere outside the project to keep the session",
    )
    assert refused(
        request(project, scratch, mutants=NAMES), "no time limit for the tests of a mutant"
    )


def test_mutants_that_do_not_fit_a_command_line_are_refused(project: Path, tmp_path: Path) -> None:
    names = tuple(f"{number:032x}" for number in range(1500))

    answer = ADAPTER.plan(
        Operation.MUTATION, request(project, tmp_path / "s", mutants=names, timeout=2.0)
    )
    fitting = ADAPTER.plan(
        Operation.MUTATION, request(project, tmp_path / "s", mutants=names[:200], timeout=2.0)
    )

    assert answer == NotSupported("mutation", "the command line would not take these mutants")
    assert isinstance(fitting, CommandPlan)


def test_a_file_whose_name_starts_with_a_dash_is_still_a_file(
    project: Path, tmp_path: Path
) -> None:
    asked = OperationRequest(root=project, lines=(("-x.py", 1, 1),), scratch=tmp_path / "s")

    plan = ADAPTER.plan(Operation.MUTATION, asked)

    assert isinstance(plan, CommandPlan) and plan.argv[-1] == "--module=-x.py"


def test_the_script_that_runs_cosmic_ray_imports_nothing_of_the_forja() -> None:
    """The interpreter of the environment of cosmic-ray runs it, and has no Forja."""
    text = cosmic_ray.DRIVER.read_text(encoding="utf-8")

    assert cosmic_ray.DRIVER.is_file()
    assert "import forja" not in text and "from forja" not in text


def installed(home: Path, *, marker: bool = True, tool: bool = True) -> Path:
    """An environment as the Forja leaves the one of cosmic-ray, and the folder of its scripts."""
    scripts = home / SCRIPTS
    scripts.mkdir(parents=True)
    (scripts / f"python{SUFFIX}").write_bytes(b"")
    if tool:
        (scripts / f"cosmic-ray{SUFFIX}").write_bytes(b"")
    if marker:
        (home / ".forja-installed").write_text("{}", encoding="utf-8")
    return scripts


def test_cosmic_ray_is_found_by_the_environment_the_forja_installed_it_in(tmp_path: Path) -> None:
    scripts = installed(tmp_path / "tools" / "cosmic-ray" / "8.9.0")
    other = tmp_path / "other"
    other.mkdir()
    path = os.pathsep.join([str(other), str(scripts)])

    assert cosmic_ray.find_cosmic_ray({"PATH": path}) == scripts / f"python{SUFFIX}"
    assert cosmic_ray.find_cosmic_ray({"PATH": str(other)}) is None
    assert cosmic_ray.find_cosmic_ray({"PATH": ""}) is None


def test_a_cosmic_ray_the_user_installed_is_not_taken_for_the_one_of_the_forja(
    tmp_path: Path,
) -> None:
    of_the_user = installed(tmp_path / "venv", marker=False)
    another_tool = installed(tmp_path / "tools" / "mypy" / "2.4.1", tool=False)

    assert cosmic_ray.find_cosmic_ray({"PATH": str(of_the_user)}) is None
    assert cosmic_ray.find_cosmic_ray({"PATH": str(another_tool)}) is None


def test_a_folder_that_is_not_named_whole_is_never_searched(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    installed(tmp_path / "home")
    monkeypatch.chdir(tmp_path)

    assert cosmic_ray.find_cosmic_ray({"PATH": os.path.join("home", SCRIPTS)}) is None


def test_without_a_path_given_the_one_of_the_process_is_searched(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    scripts = installed(tmp_path / "home")
    monkeypatch.setenv("PATH", str(scripts))

    assert cosmic_ray.find_cosmic_ray() == scripts / f"python{SUFFIX}"
