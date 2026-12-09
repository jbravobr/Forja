"""Runs cosmic-ray for the Forja, in the two steps the Forja takes with it.

It is run as a script by the interpreter of the cosmic-ray the Forja installed, which has
cosmic-ray and not the Forja, so it imports nothing of the Forja's. Everything is done by
cosmic-ray: its own commands (``init``, ``exec``, ``dump``) and, to skip the mutants that are not
to run, what its own filters do to a session. This script only puts them in order. Usage:

    python cosmic_ray_driver.py list --session <file> --report <file> --module <file>...
    python cosmic_ray_driver.py run --session <file> --report <file> --timeout <seconds>
        --mutant <name>... -- <test command>

``list`` makes the session: every mutant cosmic-ray can make of the modules, none of them run.
``run`` takes a copy of that session, skips every mutant but the ones named, and runs those, one
after the other, in the directory it is started in: cosmic-ray writes each mutant over the file,
runs the test command and puts the file back. Each step writes, as its report, what
``cosmic-ray dump`` prints of its session. The settings and the copy of the session are written
beside the report.

The exit code is the one of the first command of cosmic-ray that fails, or zero.
"""

import argparse
import contextlib
import os
import shlex
import shutil
import sys
from pathlib import Path

# cosmic-ray is in the environment this script runs in, never in the one of the Forja: the type
# checker of the Forja does not find it.


def _settings(path: Path, values: dict[str, object]) -> None:
    from cosmic_ray.config import (  # type: ignore[import-not-found]
        ConfigDict,
        serialize_config,
    )

    path.write_text(serialize_config(ConfigDict(values)), encoding="utf-8")


def _cosmic_ray(*arguments: str) -> int:
    from cosmic_ray.cli import main  # type: ignore[import-not-found]

    return int(main(list(arguments)) or 0)


def _dump(session: Path, report: Path) -> int:
    with report.open("w", encoding="utf-8") as out, contextlib.redirect_stdout(out):
        return _cosmic_ray("dump", str(session))


def _skip_all_but(session: Path, names: frozenset[str]) -> None:
    """As the filters of cosmic-ray do: the mutant that is not to run gets a result that says it
    was skipped, and ``exec`` only runs the ones with no result."""
    from cosmic_ray.work_db import WorkDB, use_db  # type: ignore[import-not-found]
    from cosmic_ray.work_item import (  # type: ignore[import-not-found]
        WorkerOutcome,
        WorkResult,
    )

    with use_db(str(session), WorkDB.Mode.open) as database:
        skipped = [item.job_id for item in database.pending_work_items if item.job_id not in names]
        if skipped:
            result = WorkResult(worker_outcome=WorkerOutcome.SKIPPED, output="not chosen")
            database.set_multiple_results(skipped, result)


def _folder_of(report: Path) -> None:
    """Make the folder the report goes to. And where nothing says what the home of the user is,
    say it is that folder: the parser cosmic-ray reads the code with asks for the home when it
    is loaded, to know where its cache would be, and breaks without an answer."""
    report.parent.mkdir(parents=True, exist_ok=True)
    try:
        Path("~").expanduser()
    except RuntimeError:
        os.environ["USERPROFILE" if os.name == "nt" else "HOME"] = str(report.parent.resolve())


def _list(asked: argparse.Namespace) -> int:
    report = Path(asked.report)
    _folder_of(report)
    Path(asked.session).parent.mkdir(parents=True, exist_ok=True)
    settings = report.with_name("list.toml")
    _settings(settings, {"module-path": list(asked.module), "excluded-modules": []})
    code = _cosmic_ray("init", str(settings), asked.session)
    return code or _dump(Path(asked.session), report)


def _run(asked: argparse.Namespace, test_command: list[str]) -> int:
    report = Path(asked.report)
    _folder_of(report)
    session, settings = report.with_name("session.sqlite"), report.with_name("run.toml")
    shutil.copyfile(asked.session, session)
    _skip_all_but(session, frozenset(asked.mutant))
    _settings(
        settings,
        {
            # cosmic-ray splits the command as a POSIX shell would
            "test-command": shlex.join(test_command),
            "timeout": asked.timeout,
            "distributor": {"name": "local"},
        },
    )
    code = _cosmic_ray("exec", str(settings), str(session))
    return code or _dump(session, report)


def main(argv: list[str]) -> int:
    own, separator, test_command = argv, "", []
    if "--" in argv:
        at = argv.index("--")
        own, separator, test_command = argv[:at], "--", argv[at + 1 :]
    parser = argparse.ArgumentParser(prog="cosmic_ray_driver.py")
    steps = parser.add_subparsers(dest="step", required=True)
    listing = steps.add_parser("list")
    listing.add_argument("--module", action="append", required=True)
    running = steps.add_parser("run")
    running.add_argument("--timeout", type=float, required=True)
    running.add_argument("--mutant", action="append", required=True)
    for step in (listing, running):
        step.add_argument("--session", required=True)
        step.add_argument("--report", required=True)
    asked = parser.parse_args(own)
    if asked.step == "list":
        return _list(asked)
    if not separator or not test_command:
        parser.error("run needs the test command after --")
    return _run(asked, test_command)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
