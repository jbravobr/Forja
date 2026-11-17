"""PIT, which makes and runs the mutants of a Java project, as seen in real runs of PIT 1.30.2.

The Forja installs it in its own folder: the jars of its command line, its plugin for JUnit 5 and
the two libraries its XML report needs. No project has to declare it. It is started from the build
of the project (``init_scripts/mutation.init.gradle``), which is what knows the classes and the
classpath of the tests.

PIT changes the compiled classes and cannot be told lines: it is told the classes of the files the
attempt changed, runs every mutant of theirs, and whoever reads the report keeps the ones of the
lines of the attempt.
"""

import os
import re
from collections.abc import Iterable, Mapping
from pathlib import Path, PurePosixPath

from forja.core.reports import MUTATION_DIRECTORY

TOOL = "pit"  # the name the manifest of tools gives it
REPORT = f"{MUTATION_DIRECTORY}/mutations.xml"
_COMMAND_LINE = "pitest-command-line-*.jar"
_PACKAGE = re.compile(r"^\s*package\s+([\w.]+)\s*;", re.MULTILINE)
# a class by its whole name: what goes on a command line is only ever this
_CLASS = re.compile(r"^[A-Za-z_$][\w$]*(\.[A-Za-z_$][\w$]*)*$")


def find_pit(environ: Mapping[str, str] | None = None) -> Path | None:
    """The folder of the jars of the PIT the Forja installed, or ``None`` when there is none. The
    folder is on the PATH the Forja hands its children, as the folder of every tool it
    installs."""
    path = (environ or {}).get("PATH")
    for directory in (os.environ.get("PATH", "") if path is None else path).split(os.pathsep):
        # as ``locate_in_path``, never a folder that is not named whole
        if os.path.isabs(directory) and any(Path(directory).glob(_COMMAND_LINE)):
            return Path(directory)
    return None


def classes(root: Path, files: Iterable[str]) -> tuple[str, ...] | None:
    """The class each of ``files`` is named after, with its package, in the order of the files.
    ``None`` when one of them cannot be read or names no class: PIT is told classes, and a name
    that is not one could be read as anything else by what starts it."""
    found: list[str] = []
    for file in sorted(set(files)):
        try:
            text = (root / file).read_text(encoding="utf-8")
        except (OSError, ValueError):
            return None
        package = _PACKAGE.search(text)
        name = PurePosixPath(file.replace("\\", "/")).stem
        qualified = f"{package.group(1)}.{name}" if package else name
        if _CLASS.fullmatch(qualified) is None:
            return None
        found.append(qualified)
    return tuple(found)
