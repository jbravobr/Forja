"""Stryker.NET, which makes and runs the mutants of a C# project, as seen in real runs of
Stryker.NET 5.1.0.

The Forja installs it in its own folder: the package of the tool, whose assembly ``dotnet`` runs
(it asks for the runtime of .NET 10, whatever the project targets). No project has to declare it,
and it writes nothing in the project: the report goes where it is told, and the configuration is
the Forja's (``stryker_forja.json``, beside this file), named on the command line.

It is told where the mutants may be by ``--mutate``: a pattern for each file, with the runs of
characters the mutants have to lie whole inside. A run of lines is said that way, from the first
character of its first line to the end of its last. The pattern is matched against the whole path
of a file, so it starts with ``**/``.
"""

import os
from collections.abc import Iterable, Mapping
from pathlib import Path

from forja.core.reports import MUTATION_DIRECTORY

TOOL = "stryker-net"  # the name the manifest of tools gives it
ASSEMBLY = "Stryker.CLI.dll"
CONFIG = Path(__file__).with_name("stryker_forja.json")
# Stryker.NET writes ``reports/<name>.json`` in the folder it is given for its output
OUTPUT = MUTATION_DIRECTORY
REPORT = f"{OUTPUT}/reports/mutation.json"
# What makes Stryker.NET read the name of a file as a pattern, or as the runs of characters that
# come after one.
_GLOB_CHARACTERS = frozenset("*?[]{}!")


def find_stryker(environ: Mapping[str, str] | None = None) -> Path | None:
    """The assembly of the Stryker.NET the Forja installed, or ``None`` when there is none. Its
    folder is on the PATH the Forja hands its children, as the folder of every tool it installs.
    A ``dotnet-stryker`` the user installed is not looked for: it may be of another version."""
    path = (environ or {}).get("PATH")
    for directory in (os.environ.get("PATH", "") if path is None else path).split(os.pathsep):
        # as ``locate_in_path``, never a folder that is not named whole
        if os.path.isabs(directory) and (Path(directory) / ASSEMBLY).is_file():
            return Path(directory) / ASSEMBLY
    return None


def reads_as_pattern(file: str) -> bool:
    return bool(set(file) & _GLOB_CHARACTERS)


def _units(text: str) -> int:
    """How long the compiler of C# takes ``text`` to be: it counts as UTF-16 does."""
    return len(text.encode("utf-16-le")) // 2


def spans(text: str, runs: Iterable[tuple[int, int]]) -> str:
    """The runs of lines ``runs`` (from one, the last included) of ``text`` as Stryker.NET reads
    them after a pattern: ``{start..end}`` for each, the place of the first character of the
    first line and the one after the last character of the last. A run that starts after the
    last line of the text is left out, and one that ends after it ends with the text."""
    starts, at = [], 0
    for line in text.split("\n"):
        starts.append(at)
        at += _units(line) + 1
    end_of_text = at - 1
    found = []
    for first, last in runs:
        if first > len(starts):
            continue
        end = starts[last] - 1 if last < len(starts) else end_of_text
        found.append(f"{{{starts[first - 1]}..{end}}}")
    return "".join(found)


def patterns(root: Path, lines: Iterable[tuple[str, int, int]]) -> tuple[str, ...]:
    """What ``--mutate`` is given for the runs of lines ``lines`` of the project at ``root``: one
    pattern for each file, in the order of the names. Raises ``OSError`` or ``ValueError`` for a
    file that cannot be read as the compiler reads it."""
    by_file: dict[str, list[tuple[int, int]]] = {}
    for file, first, last in lines:
        by_file.setdefault(file.replace("\\", "/"), []).append((first, last))
    found = []
    for file, runs in sorted(by_file.items()):
        # the compiler leaves the mark of the encoding out of what it counts
        text = (root / file).read_bytes().decode("utf-8-sig")
        said = spans(text, sorted(runs))
        if said:
            found.append(f"**/{file}{said}")
    return tuple(found)


def argv(
    dotnet: tuple[str, ...],
    assembly: Path,
    solution: str | None,
    mutate: tuple[str, ...],
    workers: int | None,
) -> tuple[str, ...]:
    """Stryker.NET in the directory of the solution, or of the test project when there is no
    solution: the configuration of the Forja, the JSON report in ``OUTPUT``, and the mutants
    only where ``mutate`` says."""
    return (
        *dotnet,
        str(assembly),
        "--config-file",
        str(CONFIG),
        *(("--solution", solution) if solution is not None else ()),
        "--reporter",
        "json",
        "--output",
        OUTPUT,
        "--skip-version-check",  # no question to the network about a newer Stryker.NET
        *(("--concurrency", str(workers)) if workers is not None else ()),
        *(part for pattern in mutate for part in ("--mutate", pattern)),
    )
