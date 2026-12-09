"""Stands for the mutation tool of a language: writes the report it is handed, where it is told,
and leaves a file of its own beside the code, as a tool that works on the files would."""

import os
import sys
import time
from pathlib import Path

here = Path.cwd()
(here / "left-by-the-tool.txt").write_text("a mutated file, a cache, a report", encoding="utf-8")
time.sleep(float(os.environ.get("FAKE_SLEEP", "0")))
report = os.environ.get("FAKE_REPORT")
if report is not None:
    target = here / os.environ["FAKE_REPORT_PATH"]
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(report, encoding="utf-8")
done = os.environ.get("FAKE_DONE")
if done is not None:  # a file for each run that got to its end, named after where it ran
    Path(done).mkdir(parents=True, exist_ok=True)
    (Path(done) / here.name).write_text("", encoding="utf-8")
sys.exit(int(os.environ.get("FAKE_EXIT", "0")))
