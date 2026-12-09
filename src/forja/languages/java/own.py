"""The formatter and the linter the Forja brings to a Java project that declares none:
google-java-format and PMD with its own starting rules (``quickstart.xml``), as seen in real runs
of google-java-format 2.0.0 and PMD 7.29.0.

A project that declares Spotless, or any of Checkstyle, PMD and SpotBugs, is measured by what it
declares, through its build tool; these two only stand in where there is nothing declared. Both
are installed by the Forja and found on the PATH. Neither goes through Maven or Gradle, so one
command serves both build tools.

google-java-format takes files, never a directory, and reads a list of them from a file only
when no path has a space in it. PMD reads its list one path per line.
"""

import hashlib
import os
from collections.abc import Mapping
from pathlib import Path

from forja.core.adapters.common import fits_command_line
from forja.core.adapters.executor import locate_in_path
from forja.core.paths import forja_home

FORMATTER = "google-java-format"
LINTER = "pmd"
RULES = "rulesets/java/quickstart.xml"
_MAIN = "net.sourceforge.pmd.cli.PmdCli"


def default_cache_dir() -> Path:
    """Where the lists of files the two tools are handed are written: the Forja's home, which
    belongs to this user (never the shared temporary directory)."""
    return forja_home() / "java-probe"


def find_google_java_format(environ: Mapping[str, str] | None = None) -> tuple[str, ...] | None:
    """The google-java-format on the PATH, or ``None`` when there is none."""
    found = locate_in_path(FORMATTER, (environ or {}).get("PATH"))
    return (str(found),) if found else None


def find_pmd(environ: Mapping[str, str] | None = None) -> Path | None:
    """The folder of the PMD on the PATH (the one that holds ``bin``, ``conf`` and ``lib``), or
    ``None`` when there is none. PMD's launcher is a script; Java is started on its classes
    instead, so no shell stands between the Forja and the paths it names."""
    found = locate_in_path(LINTER, (environ or {}).get("PATH"))
    if found is None:
        return None
    home = found.resolve().parent.parent
    return home if (home / "lib").is_dir() else None


def sources(root: Path, skipped: frozenset[str]) -> tuple[str, ...]:
    """Every Java file under ``root``, relative to it, outside the directories a build writes."""
    found: list[str] = []
    for directory, names, files in os.walk(root):
        names[:] = sorted(name for name in names if name not in skipped)
        here = Path(directory).relative_to(root)
        found.extend((here / name).as_posix() for name in sorted(files) if name.endswith(".java"))
    return tuple(found)


def _listed(files: tuple[str, ...], lists: Path) -> Path:
    """A file that names ``files``, one in each line. Its name is made from what it says, so the
    same files give the same file."""
    text = "\n".join(files) + "\n"
    path = lists / f"{hashlib.sha256(text.encode('utf-8')).hexdigest()[:32]}.txt"
    if not path.is_file():
        lists.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    return path


def format_argv(
    tool: tuple[str, ...], files: tuple[str, ...], *, check_only: bool, lists: Path
) -> tuple[str, ...] | None:
    """google-java-format over ``files``: it names the ones it would change, or rewrites them.
    ``None`` when the command line does not take them and the list cannot go in a file.

    Every path is given from ``./``: a file of the repository called ``-x.java`` or ``@x.java``
    would otherwise be read as an option, or as a file of options."""
    mode = "--dry-run" if check_only else "--replace"
    named = tuple(f"./{name}" for name in files)
    argv = (*tool, mode, *named)
    if fits_command_line(argv):
        return argv
    if any(character.isspace() for name in named for character in name):
        return None
    return (*tool, mode, f"@{_listed(named, lists)}")


def lint_argv(java: str, home: Path, files: tuple[str, ...], lists: Path) -> tuple[str, ...]:
    """PMD over ``files``, or over everything below the directory it runs in when there are
    none. It always ends well: what it found, and what it could not read, are in what it prints."""
    classpath = os.pathsep.join((str(home / "conf"), str(home / "lib" / "*")))
    target = ("--file-list", str(_listed(files, lists))) if files else ("-d", ".")
    return (
        *(java, "-cp", classpath, _MAIN, "check"),
        *target,
        *("-R", RULES, "-f", "text"),
        *("--no-cache", "--no-progress", "--no-fail-on-violation", "--no-fail-on-error"),
    )
