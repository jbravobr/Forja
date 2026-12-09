"""cosmic-ray, which makes and runs the mutants of a Python project, as seen in real runs of
cosmic-ray 8.9.0.

The Forja installs it in an environment of its own, apart from the one of the project: no project
has to depend on it. It writes nothing in the project either: its settings, its session and its
report go where it is told, and it runs from outside, through a script of the Forja
(``cosmic_ray_driver.py``, beside this file) that the interpreter of that environment runs.

Unlike the other tools, cosmic-ray does not choose the tests of a mutant, runs one mutant at a
time and cannot be told lines; it lists every mutant it can make of a file and runs the ones
that are left in its session. So the Forja takes two steps with it. In the first it lists the
mutants of the files of the attempt. In the second it runs the ones the Forja chose, in the copy
it is started in: the Forja starts it once for each copy it wants at work.
"""

import os
import sys
from collections.abc import Mapping
from pathlib import Path

from forja.core.reports import MUTATION_DIRECTORY

TOOL = "cosmic-ray"  # the name the manifest of tools gives it
DRIVER = Path(__file__).with_name("cosmic_ray_driver.py")
REPORT = f"{MUTATION_DIRECTORY}/cosmic-ray.jsonl"
SESSION = "cosmic-ray.sqlite"  # in the scratch directory: every copy reads the same list
# what the Forja leaves in the folder of a tool it installed whole
_MARKER = ".forja-installed"
_SCRIPTS = "Scripts" if sys.platform == "win32" else "bin"
_SUFFIX = ".exe" if sys.platform == "win32" else ""


def find_cosmic_ray(environ: Mapping[str, str] | None = None) -> Path | None:
    """The interpreter of the environment the Forja installed cosmic-ray in, or ``None`` when
    there is none. The folder of the scripts of that environment is on the PATH the Forja hands
    its children, as the folder of every tool it installs. A ``cosmic-ray`` the user installed is
    not looked for: it may be of another version."""
    path = (environ or {}).get("PATH")
    for directory in (os.environ.get("PATH", "") if path is None else path).split(os.pathsep):
        folder = Path(directory)
        # as ``locate_in_path``, never a folder that is not named whole
        if not os.path.isabs(directory) or folder.name != _SCRIPTS:
            continue
        python = folder / f"python{_SUFFIX}"
        installed = (folder.parent / _MARKER).is_file() and python.is_file()
        if installed and (folder / f"{TOOL}{_SUFFIX}").is_file():
            return python
    return None


def _driver(python: Path, step: str, session: Path) -> tuple[str, ...]:
    # ``-I``: the interpreter of cosmic-ray reads nothing of the project, neither the directory
    # it runs in nor ``PYTHONPATH``, which is there for the tests
    return (str(python), "-I", str(DRIVER), step, "--session", str(session), "--report", REPORT)


def list_argv(python: Path, session: Path, modules: tuple[str, ...]) -> tuple[str, ...]:
    """The first step, in the directory of the project: every mutant cosmic-ray can make of
    ``modules`` (files, relative to that directory) goes into the session and into the report."""
    # with ``=``: a file whose name starts with a dash is still a file
    return (*_driver(python, "list", session), *(f"--module={module}" for module in modules))


def run_argv(
    python: Path,
    session: Path,
    mutants: tuple[str, ...],
    timeout: float,
    test_command: tuple[str, ...],
) -> tuple[str, ...]:
    """The second step, in the directory of a copy of the project: of the mutants of the session
    the first step made, the ones named ``mutants`` run, each with ``timeout`` seconds for
    ``test_command``, and the report says what the tests did about each."""
    return (
        *_driver(python, "run", session),
        "--timeout",
        f"{timeout:.3f}",
        *(f"--mutant={mutant}" for mutant in mutants),
        "--",
        *test_command,
    )
