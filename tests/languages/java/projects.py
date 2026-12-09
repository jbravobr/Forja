"""One small Java project, as Maven and as Gradle build it, for the tests of this folder that run
the real tools with each of the two."""

import os
import shutil
import subprocess
import tempfile
from pathlib import Path

import pytest

from forja.core.adapters import CommandPlan

MAVEN_POM = """<?xml version="1.0" encoding="UTF-8"?>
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
      <groupId>org.junit.jupiter</groupId>
      <artifactId>junit-jupiter</artifactId>
      <version>5.10.2</version>
      <scope>test</scope>
    </dependency>
  </dependencies>
</project>
"""
GRADLE_BUILD = """plugins { id 'java' }
java { sourceCompatibility = JavaVersion.VERSION_17 }
repositories { mavenCentral() }
dependencies {
  testImplementation 'org.junit.jupiter:junit-jupiter:5.10.2'
  testRuntimeOnly 'org.junit.platform:junit-platform-launcher'
}
test { useJUnitPlatform() }
"""
CALC = """package com.acme;

public final class Calc {
  public static int add(int a, int b) {
    return a + b;
  }

  public static int sub(int a, int b) {
    return a - b;
  }
}
"""
CALC_TEST = """package com.acme;

import static org.junit.jupiter.api.Assertions.assertEquals;

import org.junit.jupiter.api.Nested;
import org.junit.jupiter.api.Test;

class CalcTest {
  @Test
  void adds() {
    assertEquals(5, Calc.add(2, 3));
  }

  @Nested
  class Subtracao {
    @Test
    void subtracts() {
      assertEquals(2, Calc.sub(3, 1));
    }
  }
}
"""
SUM_TEST = """package com.acme;

import static org.junit.jupiter.api.Assertions.assertEquals;

import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.ValueSource;
import org.junit.jupiter.api.Test;

class SumTest {
  @Test
  void soma() {
    assertEquals(7, Calc.add(3, 4));
  }

  @ParameterizedTest
  @ValueSource(ints = {1, 2})
  void dobro(int x) {
    assertEquals(2 * x, Calc.add(x, x));
  }
}
"""
PRODUCTION = "src/main/java/com/acme/Calc.java"


def write_project(root: Path, tool: str) -> None:
    """The project as Maven or as Gradle builds it."""
    files = {
        "pom.xml": MAVEN_POM,
        "build.gradle": GRADLE_BUILD,
        "settings.gradle": "rootProject.name = 'calc'\n",
        PRODUCTION: CALC,
        "src/test/java/com/acme/CalcTest.java": CALC_TEST,
        "src/test/java/com/acme/SumTest.java": SUM_TEST,
    }
    of_the_other = ("build.gradle", "settings.gradle") if tool == "maven" else ("pom.xml",)
    for name, text in files.items():
        if name in of_the_other:
            continue
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8", newline="\n")


def run(plan: CommandPlan) -> subprocess.CompletedProcess[str]:
    """Runs the plan with its output in a file, not a pipe: a Gradle daemon the run starts keeps
    the handles it inherits, and a pipe would be waited on until that daemon ends."""
    env = {**os.environ, **plan.env_set}
    with tempfile.TemporaryFile() as output:
        done = subprocess.run(
            plan.argv,
            cwd=plan.cwd,
            env=env,
            stdin=subprocess.DEVNULL,
            stdout=output,
            stderr=subprocess.STDOUT,
            timeout=300,
            check=False,
        )
        output.seek(0)
        text = output.read().decode("utf-8", errors="replace")
    return subprocess.CompletedProcess(done.args, done.returncode, text, "")


@pytest.fixture(params=["maven", "gradle"])
def tool(request: pytest.FixtureRequest) -> str:
    """Each build tool in turn; a test is skipped without it or without a JDK."""
    name = "mvn" if request.param == "maven" else "gradle"
    if shutil.which(name) is None or shutil.which("java") is None:
        pytest.skip(f"{request.param} and a JDK are not installed")
    return str(request.param)


@pytest.fixture
def project(tmp_path: Path, tool: str) -> Path:
    root = tmp_path / "calc"
    write_project(root, tool)
    return root
