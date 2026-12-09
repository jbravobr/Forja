"""Mutation of a Java project, for real, as Gradle and as Maven build it: PIT makes and runs the
mutants, started from the build, and the gate judges the ones of the lines of the attempt by the
method.

Needs a JDK, the build tool and the PIT the Forja installs on the PATH (and, the first time, the
network for what the build resolves); the tests are skipped without them.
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
from forja.core.gates.models import (
    Approved,
    FindingKind,
    GateResult,
    Inconclusive,
    InconclusiveReason,
    Rejected,
)
from forja.core.states import ExecutionState, Level
from forja.languages.java import JavaAdapter
from forja.languages.java.adapter import JAVA_ENVIRONMENT
from forja.languages.java.pit import find_pit
from tests.checks.support import RUN, sinks
from tests.core.events.support import FakeClock
from tests.core.idempotency.conftest import Repo

PIT = find_pit()
pytestmark = [
    pytest.mark.slow,
    pytest.mark.skipif(
        shutil.which("java") is None or PIT is None,
        reason="a JDK and the PIT of the Forja are not installed",
    ),
]

POM = """<?xml version="1.0" encoding="UTF-8"?>
<project xmlns="http://maven.apache.org/POM/4.0.0">
  <modelVersion>4.0.0</modelVersion>
  <groupId>com.acme</groupId>
  <artifactId>calc</artifactId>
  <version>1.0</version>
  <properties>
    <maven.compiler.release>17</maven.compiler.release>
    <project.build.sourceEncoding>UTF-8</project.build.sourceEncoding>
  </properties>
  <dependencies>
    <dependency>
      <groupId>GROUP</groupId>
      <artifactId>ARTIFACT</artifactId>
      <version>VERSION</version>
      <scope>test</scope>
    </dependency>
  </dependencies>
</project>
"""


def pom(group: str, artifact: str, version: str) -> str:
    return POM.replace("GROUP", group).replace("ARTIFACT", artifact).replace("VERSION", version)


JUNIT5 = """plugins { id 'java' }
java { sourceCompatibility = JavaVersion.VERSION_17 }
repositories { mavenCentral() }
dependencies {
  testImplementation 'org.junit.jupiter:junit-jupiter:5.10.2'
  testRuntimeOnly 'org.junit.platform:junit-platform-launcher'
}
test { useJUnitPlatform() }
"""
JUNIT4 = """plugins { id 'java' }
java { sourceCompatibility = JavaVersion.VERSION_17 }
repositories { mavenCentral() }
dependencies { testImplementation 'junit:junit:4.13.2' }
"""
PRODUCTION = "src/main/java/com/acme/Calc.java"
TESTS = "src/test/java/com/acme/CalcTest.java"
HEAD = (
    "package com.acme;\n\nimport java.util.ArrayList;\nimport java.util.List;\n"
    "import java.util.logging.Logger;\n\npublic final class Calc {\n"
    '  private static final Logger LOG = Logger.getLogger("calc");\n'
    "  private final List<Integer> seen = new ArrayList<>();\n\n"
    "  public static int add(int a, int b) {\n    return a + b;\n  }\n"
)
CALC = HEAD + "}\n"
SUB_LINE = 16
WITH_SUB = HEAD + "\n  public static int sub(int a, int b) {\n    return a - b;\n  }\n}\n"
# a line of log, a call that is a statement of its own, and a value the mutators leave alone
WITH_KEEP = HEAD + (
    "\n  public int keep(int a, int b) {\n"
    '    LOG.info("keep " + (a + b));\n'
    "    seen.add(a);\n"
    "    return seen.size();\n  }\n}\n"
)
JUPITER = (
    "package com.acme;\n\nimport static org.junit.jupiter.api.Assertions.assertEquals;\n\n"
    "import org.junit.jupiter.api.Test;\n\nclass CalcTest {\n"
    "  @Test\n  void adds() {\n    assertEquals(5, Calc.add(2, 3));\n  }\n"
)
VINTAGE = (
    "package com.acme;\n\nimport static org.junit.Assert.assertEquals;\n\n"
    "import org.junit.Test;\n\npublic class CalcTest {\n"
    "  @Test\n  public void adds() {\n    assertEquals(5, Calc.add(2, 3));\n  }\n"
)


def write(root: Path, name: str, text: str) -> None:
    path = root / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")


# The files that make the project one of each build tool, with JUnit 5 and with JUnit 4. Maven
# leaves the launcher of the JUnit Platform to Surefire; the Gradle build declares it.
BUILDS = {
    ("gradle", 5): {"build.gradle": JUNIT5, "settings.gradle": "rootProject.name = 'calc'\n"},
    ("gradle", 4): {"build.gradle": JUNIT4, "settings.gradle": "rootProject.name = 'calc'\n"},
    ("maven", 5): {"pom.xml": pom("org.junit.jupiter", "junit-jupiter", "5.10.2")},
    ("maven", 4): {"pom.xml": pom("junit", "junit", "4.13.2")},
}


@pytest.fixture(params=["gradle", "maven"])
def tool(request: pytest.FixtureRequest) -> str:
    if shutil.which("mvn" if request.param == "maven" else "gradle") is None:
        pytest.skip(f"{request.param} is not installed")
    return str(request.param)


def judge(
    repo: Repo,
    tmp_path: Path,
    change: dict[str, str],
    tool: str,
    *,
    junit: int = 5,
    coverage: bool = False,
    tests: bool = True,
) -> GateResult:
    """Commit the project, then write ``change`` over it and judge the files it has: by the
    mutation check or, with ``coverage``, by the coverage check. Without ``tests`` the project
    has no test class at all."""
    base = {
        **BUILDS[tool, junit],
        ".gitignore": "build/\n.gradle/\ntarget/\n",
        PRODUCTION: CALC,
        TESTS: (JUPITER if junit == 5 else VINTAGE) + "}\n",
    }
    if not tests:
        del base[TESTS]
    for name, text in base.items():
        write(repo.path, name, text)
    repo.sh("add", "-A")
    repo.sh("commit", "-m", "project")
    for name, text in change.items():
        write(repo.path, name, text)

    log = EventLog.open(tmp_path / "events.jsonl", RUN, clock=FakeClock())
    log.append_transition(Level.EXECUTION, RUN, None, ExecutionState.PREPARING)
    wanted = {name.upper() for name in JAVA_ENVIRONMENT} | {"TEMP", "TMP", "SYSTEMROOT", "PATHEXT"}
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
    adapter = JavaAdapter(pit=PIT)
    adapter.detect(repo.path)
    production = tuple(name for name in change if "/main/" in name)
    data = GateInput(Path("."), "c" * 40, "t", "s", "a", values={})
    if coverage:
        held = CoverageCheck(tools, adapter, repo.path, changes, production, "java")
        return asyncio.run(held.evaluate(data))
    check = MutationCheck(
        tools, adapter, repo.path, changes, production, host_env, language="java", seed="run"
    )
    return asyncio.run(check.evaluate(data))


def findings(result: GateResult) -> list[tuple[str, str]]:
    assert isinstance(result, Rejected), result
    assert {f.kind for f in result.findings} == {FindingKind.LIVE_MUTANT}
    return sorted((f.target, f.message) for f in result.findings)


def test_a_new_method_the_tests_check_is_approved_and_the_project_is_left_as_it_was(
    repo: Repo, tmp_path: Path, tool: str
) -> None:
    checks = (
        JUPITER + "\n  @Test\n  void subtracts() {\n    assertEquals(2, Calc.sub(3, 1));\n  }\n}\n"
    )

    result = judge(repo, tmp_path, {PRODUCTION: WITH_SUB, TESTS: checks}, tool)

    assert isinstance(result, Approved)
    # PIT ran in a copy: neither its report nor anything else of it is in the worktree
    assert not (repo.path / ".forja-mutation").exists()
    changed = repo.sh("status", "--porcelain").split()
    assert sorted(name for name in changed if "/" in name) == [PRODUCTION, TESTS]


def test_a_test_that_only_calls_is_rejected_with_the_change_no_test_noticed(
    repo: Repo, tmp_path: Path, tool: str
) -> None:
    calls = JUPITER + "\n  @Test\n  void subtracts() {\n    Calc.sub(3, 1);\n  }\n}\n"

    result = judge(repo, tmp_path, {PRODUCTION: WITH_SUB, TESTS: calls}, tool)

    only_on_the_subtraction(result)


def test_a_new_line_no_test_runs_is_rejected_by_the_coverage_check(
    repo: Repo, tmp_path: Path, tool: str
) -> None:
    result = judge(repo, tmp_path, {PRODUCTION: WITH_SUB}, tool, coverage=True)

    assert isinstance(result, Rejected), result
    assert [(f.target, f.kind) for f in result.findings] == [
        (f"{PRODUCTION}:{SUB_LINE}", FindingKind.UNTESTED_LINE)
    ]


def only_on_the_subtraction(result: GateResult) -> None:
    """One finding, on the line of ``return a - b;``. Two mutants live there, the sign changed
    and the value returned made zero, and the line shows one of them."""
    ((target, message),) = findings(result)
    assert target == f"{PRODUCTION}:{SUB_LINE}"
    assert message in {
        "change not noticed (survived): a - b -> a + b",
        "change not noticed (survived): return a - b; -> replaced int return with 0",
    }


def test_a_statement_taken_out_and_a_value_returned_are_found_and_a_line_of_log_is_not(
    repo: Repo, tmp_path: Path, tool: str
) -> None:
    calls = JUPITER + "\n  @Test\n  void keeps() {\n    new Calc().keep(1, 2);\n  }\n}\n"

    result = judge(repo, tmp_path, {PRODUCTION: WITH_KEEP, TESTS: calls}, tool)

    assert findings(result) == [
        (f"{PRODUCTION}:{SUB_LINE + 1}", "change not noticed (survived): delete seen.add(a);"),
        (
            f"{PRODUCTION}:{SUB_LINE + 2}",
            "change not noticed (survived): return seen.size(); -> replaced int return with 0",
        ),
    ]


def test_a_class_pit_makes_no_mutant_of_is_approved(repo: Repo, tmp_path: Path, tool: str) -> None:
    names = "package com.acme;\n\npublic final class Names {\n  private String last;\n\n"
    names += "  public void keep(String name) {\n    this.last = name;\n  }\n}\n"
    uses = JUPITER + '\n  @Test\n  void names() {\n    new Names().keep("calc");\n  }\n}\n'

    result = judge(repo, tmp_path, {"src/main/java/com/acme/Names.java": names, TESTS: uses}, tool)

    assert isinstance(result, Approved)


def test_a_project_of_junit_4_is_mutated_without_the_plugin_for_junit_5(
    repo: Repo, tmp_path: Path, tool: str
) -> None:
    calls = VINTAGE + "\n  @Test\n  public void subtracts() {\n    Calc.sub(3, 1);\n  }\n}\n"

    result = judge(repo, tmp_path, {PRODUCTION: WITH_SUB, TESTS: calls}, tool, junit=4)

    only_on_the_subtraction(result)


# -- the file no test loads: the report of JaCoCo brings every class the build compiles ------------

SUB = "  public static int sub(int a, int b) {\n    return a - b;\n  }\n}\n"
# a new class of a package that has tests, and one of a package with no test class
UNLOADED = {
    "src/main/java/com/acme/Other.java": "package com.acme;\n\npublic final class Other {\n" + SUB,
    "src/main/java/com/acme/lone/Lone.java": (
        "package com.acme.lone;\n\npublic final class Lone {\n" + SUB
    ),
}
# the line of the class, where JaCoCo puts the constructor the compiler writes, and the body
UNRUN = sorted(
    (f"{name}:{line}", FindingKind.UNTESTED_LINE) for name in UNLOADED for line in (3, 5)
)
EXCLUDED = "src/main/java/com/acme/Excluded.java"
# the build told to leave the new class out of what it compiles
LEAVING_IT_OUT = {
    "gradle": {
        "build.gradle": JUNIT5 + "sourceSets { main { java { exclude '**/Excluded.java' } } }\n"
    },
    "maven": {
        "pom.xml": pom("org.junit.jupiter", "junit-jupiter", "5.10.2").replace(
            "</project>",
            "  <build>\n    <plugins>\n      <plugin>\n"
            "        <groupId>org.apache.maven.plugins</groupId>\n"
            "        <artifactId>maven-compiler-plugin</artifactId>\n"
            "        <configuration>\n          <excludes>\n"
            "            <exclude>**/Excluded.java</exclude>\n"
            "          </excludes>\n        </configuration>\n"
            "      </plugin>\n    </plugins>\n  </build>\n</project>",
        )
    },
}


def left_out(tool: str) -> dict[str, str]:
    return {
        **LEAVING_IT_OUT[tool],
        EXCLUDED: "package com.acme;\n\npublic final class Excluded {\n" + SUB,
    }


def test_a_new_file_no_test_loads_is_rejected_by_the_coverage_check(
    repo: Repo, tmp_path: Path, tool: str
) -> None:
    """The report of JaCoCo is made from the classes the build compiled, not from the ones the
    tests loaded, so it brings the class no test loads, with its lines as not run: in a package
    that has tests, and in one with no test class."""
    result = judge(repo, tmp_path, UNLOADED, tool, coverage=True)

    assert isinstance(result, Rejected), result
    assert sorted((f.target, f.kind) for f in result.findings) == UNRUN


def test_a_new_file_no_test_loads_gets_no_mutant(repo: Repo, tmp_path: Path, tool: str) -> None:
    # its lines are of the coverage check: only what has a test is mutated
    assert judge(repo, tmp_path, UNLOADED, tool) == Approved()


def test_the_coverage_check_cannot_judge_a_project_with_no_test_at_all(
    repo: Repo, tmp_path: Path, tool: str
) -> None:
    """With no test to run, no data of the run is written, and JaCoCo makes no report of it: the
    Maven plugin skips the goal and Gradle skips the task."""
    result = judge(repo, tmp_path, UNLOADED, tool, coverage=True, tests=False)

    assert isinstance(result, Inconclusive), result
    assert result.reason is InconclusiveReason.TOOL_FAILED
    assert "the report cannot be read" in result.detail


def test_a_new_file_the_build_leaves_out_is_not_judged_by_the_coverage_check(
    repo: Repo, tmp_path: Path, tool: str
) -> None:
    """JaCoCo only reports what the build compiled. Of a file the build leaves out the report
    says nothing, and the coverage check has no line of it to judge."""
    result = judge(repo, tmp_path, left_out(tool), tool, coverage=True)

    assert result == Approved()


def test_a_new_file_the_build_leaves_out_is_not_held_by_the_mutation_check_either(
    repo: Repo, tmp_path: Path, tool: str
) -> None:
    # PIT makes its mutants in the classes the build compiled, and there is none of this file
    assert judge(repo, tmp_path, left_out(tool), tool) == Approved()
