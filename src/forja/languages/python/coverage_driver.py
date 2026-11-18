"""Runs pytest under coverage.py and writes one JSON report, in a single process.

It is run as a script by the repository's own interpreter, which has pytest and coverage.py but
not Forja, so it imports nothing of Forja's. Usage:

    python coverage_driver.py --report <path> -- <pytest arguments>

The report is written even when tests fail: coverage of a failing run is still coverage. The exit
code is pytest's.

The report brings also the modules of the project no test loaded, with every line of theirs as
not run: coverage.py looks for them in the directories it is given as ``source``, which are the
ones the modules are imported from, added to the ``source`` the project declares. It only takes a
file that can be imported: one at the top of such a directory, or in a directory with an
``__init__.py``.
"""

import os
import sys
from pathlib import Path


def import_roots() -> list[str]:
    """The working directory and whatever of ``PYTHONPATH`` lies inside it."""
    here = Path.cwd().resolve()
    found = [here]
    for entry in os.environ.get("PYTHONPATH", "").split(os.pathsep):
        path = Path(entry).resolve() if entry else here
        if path.is_dir() and path.is_relative_to(here) and path not in found:
            found.append(path)
    return [str(path) for path in found]


def main(argv: list[str]) -> int:
    if len(argv) < 4 or argv[0] != "--report" or argv[2] != "--":
        sys.stderr.write("usage: coverage_driver.py --report <path> -- <pytest arguments>\n")
        return 2
    report = Path(argv[1])
    pytest_arguments = argv[3:]

    import coverage
    import pytest

    # "python -m pytest" puts the working directory first on the path; a script does not
    sys.path.insert(0, os.getcwd())
    recorder = coverage.Coverage(data_file=None, config_file=True)
    # never less than the project asks to have measured: its own ``source`` stays
    declared = recorder.get_option("run:source")
    kept = declared if isinstance(declared, list) else []
    recorder.set_option("run:source", [*kept, *import_roots()])
    recorder.start()
    try:
        code = int(pytest.main(pytest_arguments))
    finally:
        recorder.stop()
        report.parent.mkdir(parents=True, exist_ok=True)
        recorder.json_report(outfile=str(report), ignore_errors=True)
    return code


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
