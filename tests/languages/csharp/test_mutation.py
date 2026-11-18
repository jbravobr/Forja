"""Mutation of a C# solution, for real: Stryker.NET makes and runs the mutants, in a copy, and the
gate judges the ones of the lines of the attempt by the method.

Needs the .NET SDK, its packages (xUnit, coverlet) in the NuGet cache or reachable by the network,
and the Stryker.NET the Forja installs on the PATH; the tests are skipped without them.
"""

import asyncio
import os
import shutil
from pathlib import Path

import pytest

from forja.checks.changes import read_changes
from forja.checks.coverage_gate import CoverageCheck
from forja.checks.mutation import MutationCheck
from forja.checks.tooling import Tools
from forja.core.events import EventLog
from forja.core.gates import GateInput
from forja.core.gates.models import Approved, FindingKind, GateResult, Inconclusive, Rejected
from forja.core.states import ExecutionState, Level
from forja.languages.csharp import CSharpAdapter
from forja.languages.csharp.adapter import DOTNET_ENVIRONMENT
from forja.languages.csharp.stryker import find_stryker
from tests.checks.support import RUN, sinks
from tests.core.events.support import FakeClock
from tests.core.idempotency.conftest import Repo

STRYKER = find_stryker()
pytestmark = [
    pytest.mark.slow,
    pytest.mark.skipif(shutil.which("dotnet") is None, reason="the .NET SDK is not installed"),
]
needs_stryker = pytest.mark.skipif(
    STRYKER is None, reason="the Stryker.NET of the Forja is not installed"
)

LIBRARY = """<Project Sdk="Microsoft.NET.Sdk">
  <PropertyGroup>
    <TargetFramework>net9.0</TargetFramework>
    <Nullable>enable</Nullable>
  </PropertyGroup>
</Project>
"""
TESTS = """<Project Sdk="Microsoft.NET.Sdk">
  <PropertyGroup>
    <TargetFramework>net9.0</TargetFramework>
    <Nullable>enable</Nullable>
    <IsPackable>false</IsPackable>
  </PropertyGroup>
  <ItemGroup>
    <PackageReference Include="coverlet.collector" Version="6.0.2" />
    <PackageReference Include="Microsoft.NET.Test.Sdk" Version="17.12.0" />
    <PackageReference Include="xunit" Version="2.9.2" />
    <PackageReference Include="xunit.runner.visualstudio" Version="2.8.2" />
  </ItemGroup>
  <ItemGroup>
    <Using Include="Xunit" />
    <ProjectReference Include="../../src/Calc/Calc.csproj" />
  </ItemGroup>
</Project>
"""
# ruff: noqa: E501 - the lines of a solution file are not ours to wrap
SOLUTION = """Microsoft Visual Studio Solution File, Format Version 12.00
Project("{FAE04EC0-301F-11D3-BF4B-00C04F79EFBC}") = "Calc", "src/Calc/Calc.csproj", "{11111111-1111-1111-1111-111111111111}"
EndProject
Project("{FAE04EC0-301F-11D3-BF4B-00C04F79EFBC}") = "Calc.Tests", "tests/Calc.Tests/Calc.Tests.csproj", "{22222222-2222-2222-2222-222222222222}"
EndProject
Global
\tGlobalSection(SolutionConfigurationPlatforms) = preSolution
\t\tDebug|Any CPU = Debug|Any CPU
\tEndGlobalSection
\tGlobalSection(ProjectConfigurationPlatforms) = postSolution
\t\t{11111111-1111-1111-1111-111111111111}.Debug|Any CPU.ActiveCfg = Debug|Any CPU
\t\t{11111111-1111-1111-1111-111111111111}.Debug|Any CPU.Build.0 = Debug|Any CPU
\t\t{22222222-2222-2222-2222-222222222222}.Debug|Any CPU.ActiveCfg = Debug|Any CPU
\t\t{22222222-2222-2222-2222-222222222222}.Debug|Any CPU.Build.0 = Debug|Any CPU
\tEndGlobalSection
EndGlobal
"""
PRODUCTION = "src/Calc/Calc.cs"
TEST_FILE = "tests/Calc.Tests/CalculatorTests.cs"
CALC = (
    "namespace Calc;\n\npublic static class Calculator\n{\n"
    "    public static int Add(int a, int b)\n    {\n        return a + b;\n    }\n}\n"
)
SUB_LINE = 12
WITH_SUB = CALC.replace(
    "    }\n}\n",
    "    }\n\n    public static int Sub(int a, int b)\n    {\n        return a - b;\n    }\n}\n",
)
# a line of the console, a call that is a statement of its own, and a value no mutator changes
WITH_KEEP = "using System;\nusing System.Collections.Generic;\n\n" + CALC.replace(
    "{\n    public static int Add",
    "{\n    private static readonly List<int> Seen = new List<int>();\n\n    public static int Add",
).replace(
    "    }\n}\n",
    "    }\n\n    public static int Keep(int a, int b)\n    {\n"
    '        Console.WriteLine("keep " + (a + b));\n'
    "        Seen.Add(a);\n        return Seen.Count;\n    }\n}\n",
)
KEEP_LINE = 18  # of ``Seen.Add(a);``
NAMES = (
    'namespace Calc;\n\npublic sealed class Names\n{\n    private string last = "";\n\n'
    "    public void Keep(string name)\n    {\n        this.last = name;\n    }\n}\n"
)
TEST_ADD = (
    "using Calc;\n\nnamespace Calc.Tests;\n\npublic class CalculatorTests\n{\n"
    "    [Fact]\n    public void Adds()\n    {\n        Assert.Equal(5, Calculator.Add(2, 3));\n"
    "    }\n"
)
TEST_THAT_CHECKS = (
    TEST_ADD
    + "\n    [Fact]\n    public void Subtracts()\n    {\n"
    + "        Assert.Equal(2, Calculator.Sub(3, 1));\n    }\n}\n"
)
TEST_THAT_ONLY_CALLS = (
    TEST_ADD
    + "\n    [Fact]\n    public void Subtracts()\n    {\n        Calculator.Sub(3, 1);\n    }\n}\n"
)
TEST_THAT_IS_EMPTY = TEST_ADD + "\n    [Fact]\n    public void Subtracts()\n    {\n    }\n}\n"
BASE = {
    "Calc.sln": SOLUTION,
    ".gitignore": "bin/\nobj/\n.forja-coverage/\n",
    "src/Calc/Calc.csproj": LIBRARY,
    PRODUCTION: CALC,
    "tests/Calc.Tests/Calc.Tests.csproj": TESTS,
    TEST_FILE: TEST_ADD + "}\n",
}


def write(root: Path, name: str, text: str) -> None:
    path = root / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")


def judge(
    repo: Repo,
    tmp_path: Path,
    change: dict[str, str] | str,
    adapter: CSharpAdapter | None = None,
    coverage: bool = False,
) -> GateResult:
    """Commit the base solution, then write ``change`` over it and judge the production files it
    has: by the mutation check or, with ``coverage``, by the coverage check. A text alone is the
    test file that goes with ``Sub`` added to the calculator."""
    if isinstance(change, str):
        change = {PRODUCTION: WITH_SUB, TEST_FILE: change}
    for name, text in BASE.items():
        write(repo.path, name, text)
    repo.sh("add", "-A")
    repo.sh("commit", "-m", "solution")
    for name, text in change.items():
        write(repo.path, name, text)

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
    production = tuple(name for name in change if name.startswith("src/"))
    data = GateInput(Path("."), "c" * 40, "t", "s", "a", values={})
    adapter = adapter or CSharpAdapter(stryker=STRYKER)
    if coverage:
        held = CoverageCheck(tools, adapter, repo.path, changes, production, "csharp")
        return asyncio.run(held.evaluate(data))
    check = MutationCheck(
        tools,
        adapter,
        repo.path,
        changes,
        production,
        host_env,
        language="csharp",
        seed="run",
    )
    return asyncio.run(check.evaluate(data))


def findings(result: GateResult) -> list[tuple[str, str]]:
    assert isinstance(result, Rejected), result
    assert {f.kind for f in result.findings} == {FindingKind.LIVE_MUTANT}
    return sorted((f.target, f.message) for f in result.findings)


@needs_stryker
def test_a_new_method_the_tests_check_is_approved_and_the_project_is_left_as_it_was(
    repo: Repo, tmp_path: Path
) -> None:
    result = judge(repo, tmp_path, TEST_THAT_CHECKS)

    assert isinstance(result, Approved)
    # Stryker.NET ran in a copy: neither its report nor anything else of it is in the worktree
    assert not (repo.path / ".forja-mutation").exists()
    assert not list(repo.path.rglob("StrykerOutput"))
    changed = repo.sh("status", "--porcelain").split()
    assert sorted(name for name in changed if "/" in name) == [PRODUCTION, TEST_FILE]


@needs_stryker
def test_a_test_that_only_calls_is_rejected_with_the_change_no_test_noticed(
    repo: Repo, tmp_path: Path
) -> None:
    result = judge(repo, tmp_path, TEST_THAT_ONLY_CALLS)

    assert findings(result) == [
        (f"{PRODUCTION}:{SUB_LINE}", "change not noticed (survived): a - b -> a + b")
    ]


def test_a_new_line_no_test_runs_is_rejected_by_the_coverage_check(
    repo: Repo, tmp_path: Path
) -> None:
    result = judge(repo, tmp_path, TEST_THAT_IS_EMPTY, coverage=True)

    assert isinstance(result, Rejected)
    # the lines of the body of the new method, as the coverage tool names them
    assert {f.kind for f in result.findings} == {FindingKind.UNTESTED_LINE}
    assert f"{PRODUCTION}:{SUB_LINE}" in {f.target for f in result.findings}
    assert "no test runs this new line" in result.findings[0].message


@needs_stryker
def test_a_statement_taken_out_is_found_and_a_line_of_the_console_is_not(
    repo: Repo, tmp_path: Path
) -> None:
    calls = TEST_ADD + "\n    [Fact]\n    public void Keeps()\n    {\n"
    calls += "        Calculator.Keep(1, 2);\n    }\n}\n"

    result = judge(repo, tmp_path, {PRODUCTION: WITH_KEEP, TEST_FILE: calls})

    assert findings(result) == [
        (f"{PRODUCTION}:{KEEP_LINE}", "change not noticed (survived): delete Seen.Add(a);")
    ]


@needs_stryker
def test_a_file_whose_only_mutant_is_the_body_of_a_method_emptied_is_approved(
    repo: Repo, tmp_path: Path
) -> None:
    uses = TEST_ADD + "\n    [Fact]\n    public void Names()\n    {\n"
    uses += '        new Names().Keep("calc");\n    }\n}\n'

    result = judge(repo, tmp_path, {"src/Calc/Names.cs": NAMES, TEST_FILE: uses})

    assert isinstance(result, Approved)


def test_without_stryker_net_the_gate_cannot_say(repo: Repo, tmp_path: Path) -> None:
    result = judge(repo, tmp_path, TEST_THAT_CHECKS, CSharpAdapter())

    assert isinstance(result, Inconclusive)
    assert result.detail == (
        "mutation: stryker-net cannot run (Stryker.NET is not installed (forja instalar))"
    )
