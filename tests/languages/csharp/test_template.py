"""A project made by the C# template measures its coverage, stops its tests at the first that
fails when asked to, and has a change to it judged by the mutation gate (the .NET SDK and the
Stryker.NET of the Forja for real)."""

import asyncio
import os
import shutil
import subprocess
from pathlib import Path

import pytest

from forja.checks.changes import read_changes
from forja.checks.mutation import MutationCheck
from forja.checks.tooling import Tools
from forja.core.adapters import CommandPlan, Operation, OperationRequest, Parsed, ToolOutput
from forja.core.events import EventLog
from forja.core.gates import GateInput
from forja.core.gates.models import Approved, GateResult
from forja.core.states import ExecutionState, Level
from forja.languages.csharp import CSharpAdapter
from forja.languages.csharp.adapter import DOTNET_ENVIRONMENT
from forja.languages.csharp.stryker import find_stryker
from forja.languages.csharp.template import template
from tests.checks.support import RUN, sinks
from tests.core.events.support import FakeClock
from tests.core.idempotency.conftest import Repo
from tests.languages.csharp.test_mutation import write

STRYKER = find_stryker()
pytestmark = [
    pytest.mark.slow,
    pytest.mark.skipif(shutil.which("dotnet") is None, reason="the .NET SDK is not installed"),
]
TWICE = "    public static int Twice(int x)\n    {\n        return x * 2;\n    }\n}\n"
TWICE_TESTS = (
    "using MyTool;\nusing Xunit;\n\nnamespace MyTool.Tests;\n\npublic class TwiceTests\n{\n"
    "    [Fact]\n    public void Doubles()\n    {\n"
    "        Assert.Equal(4, MyTool.Version.Twice(2));\n    }\n}\n"
)
WRONG_TESTS = (
    "using Xunit;\n\nnamespace MyTool.Tests;\n\npublic class AaaTests\n{\n"
    "    [Fact]\n    public void Wrong()\n    {\n        Assert.Equal(3, 1 + 1);\n    }\n}\n"
)


def project(root: Path) -> None:
    for relative, text in template("my-tool").files.items():
        write(root, relative, text)


def execute(plan: CommandPlan, log: Path) -> int:
    """Run a plan with its variables, the way the core runs it, and keep the output."""
    env = {**os.environ, **plan.env_set}
    with log.open("wb") as out:
        done = subprocess.run(
            list(plan.argv),
            cwd=plan.cwd,
            env=env,
            stdout=out,
            stderr=subprocess.STDOUT,
            check=False,
        )
    return done.returncode


def test_a_project_made_by_the_template_measures_its_coverage(tmp_path: Path) -> None:
    project(tmp_path)
    plan = CSharpAdapter().plan(Operation.COVERAGE, OperationRequest(root=tmp_path))
    assert isinstance(plan, CommandPlan)

    assert execute(plan, tmp_path / "coverage.log") == 0
    reports = list((tmp_path / ".forja-coverage").glob("*/coverage.cobertura.xml"))
    assert len(reports) == 1


def test_a_whole_run_with_rerun_stops_at_the_failure(tmp_path: Path) -> None:
    root = tmp_path / "project"
    project(root)
    write(root, "tests/MyTool.Tests/AaaTests.cs", WRONG_TESTS)
    adapter = CSharpAdapter()
    plan = adapter.plan(Operation.TEST, OperationRequest(root=root, rerun=True))
    assert isinstance(plan, CommandPlan)
    log = tmp_path / "whole.log"

    code = execute(plan, log)

    assert code != 0
    parsed = adapter.parse(Operation.TEST, ToolOutput(code, log, root))
    assert isinstance(parsed, Parsed), parsed
    outcomes = {d.target.id: d.value for d in parsed.drafts if d.measurement == "test.outcome"}
    assert outcomes["MyTool.Tests.AaaTests.Wrong"] == "failed"


@pytest.mark.skipif(STRYKER is None, reason="the Stryker.NET of the Forja is not installed")
def test_the_mutation_gate_approves_a_new_method_the_template_tests_check(
    repo: Repo, tmp_path: Path
) -> None:
    project(repo.path)
    repo.sh("add", "-A")
    repo.sh("commit", "-m", "the template")
    source = repo.path / "src/MyTool/Version.cs"
    text = source.read_text(encoding="utf-8")
    source.write_text(text.rstrip()[: -len("}")] + TWICE, encoding="utf-8", newline="\n")
    write(repo.path, "tests/MyTool.Tests/TwiceTests.cs", TWICE_TESTS)

    result = judge(repo, tmp_path)

    assert isinstance(result, Approved)


def judge(repo: Repo, tmp_path: Path) -> GateResult:
    log = EventLog.open(tmp_path / "events.jsonl", RUN, clock=FakeClock())
    log.append_transition(Level.EXECUTION, RUN, None, ExecutionState.PREPARING)
    wanted = {name.upper() for name in DOTNET_ENVIRONMENT} | {
        "TEMP",
        "TMP",
        "SYSTEMROOT",
        "PATHEXT",
    }
    host_env = {**repo.env, **{k: v for k, v in os.environ.items() if k.upper() in wanted}}
    tools = Tools(
        sinks=sinks,
        log=log,
        level=Level.ATTEMPT,
        target="a",
        logs=tmp_path / "tool-logs",
        host_env=host_env,
    )
    changes = asyncio.run(read_changes(repo.git.at(repo.path)))
    check = MutationCheck(
        tools,
        CSharpAdapter(stryker=STRYKER),
        repo.path,
        changes,
        ("src/MyTool/Version.cs",),
        host_env,
        language="csharp",
        seed="run",
    )
    data = GateInput(Path("."), "c" * 40, "t", "s", "a", values={})
    return asyncio.run(check.evaluate(data))
