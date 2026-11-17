"""The Java adapter: Maven or Gradle for build and tests, Spotless (google-java-format) for
format, Checkstyle, PMD and SpotBugs for lint, and JaCoCo for coverage.

It only describes commands and reads their output; the core runs them. A formatter or linter the
project's ``pom.xml`` or build file declares runs through the build tool, as the project set it.
A project that declares no formatter is formatted by the google-java-format the Forja installs,
and one that declares no linter is checked by the PMD the Forja installs (``own``): format and
lint are measured in every Java project, as they are in every other language. Without the
Forja's tool the adapter says the operation cannot be measured (``unmeasurable``), which the
check answers as inconclusive. JaCoCo's goals are named in full, so a project needs nothing for
it. Every goal starts with
``clean`` so the reports a tool writes under ``target`` are the ones of this very run. A root
with a ``pom.xml`` is a Maven project even if it also has a Gradle build file; otherwise a
``build.gradle[.kts]`` makes it a Gradle one (``forja.languages.java.gradle``).
"""

import os
import re
from pathlib import Path

from forja.core.adapters import (
    CONTRACT_VERSION,
    CommandPlan,
    Detection,
    FileClass,
    LanguageCapability,
    NotSupported,
    Operation,
    OperationRequest,
    ParseResult,
    ProgressParser,
    ProjectTemplate,
    ToolInfo,
    ToolOutput,
    Unparseable,
    VersionProbe,
)
from forja.core.adapters.common import fits_command_line
from forja.core.adapters.executor import locate_in_path
from forja.core.adapters.ownership import dotted_names, says
from forja.core.reports import ReportFormat, ReportSpec
from forja.languages.java import gradle, own, parsers, pit, probe, selection
from forja.languages.java.manifest import declared_dependencies
from forja.languages.java.template import template

MANIFEST = "pom.xml"
CONFIG_FILES = (
    MANIFEST,
    "checkstyle.xml",
    "pmd-ruleset.xml",
    "spotbugs-exclude.xml",
    ".mvn/maven.config",
    ".mvn/jvm.config",
    ".mvn/extensions.xml",
)
JACOCO = "org.jacoco:jacoco-maven-plugin:0.8.13"
COVERAGE_REPORT = "target/site/jacoco/jacoco.xml"
SOURCE_ROOTS = ("src/main/java",)
_MAVEN_VERSION = r"Apache Maven (\d+\.\d+\.\d+\S*)"
# What Maven, Gradle and the JDK read from the environment beyond the generic list: where Java is,
# the user's repository of downloaded plugins and the settings of the user's installation.
JAVA_ENVIRONMENT = frozenset(
    {
        "JAVA_HOME",
        "MAVEN_HOME",
        "M2_HOME",
        "MAVEN_OPTS",
        "MAVEN_ARGS",
        "GRADLE_HOME",
        "GRADLE_USER_HOME",
        "GRADLE_OPTS",
        "USERPROFILE",
        "HOME",
        "APPDATA",
        "LOCALAPPDATA",
        "ProgramData",
        "ProgramFiles",
    }
)
_BASE = ("-B", "-ntp")
_NO_FAILURE = (
    "-Dcheckstyle.failOnViolation=false",
    "-Dpmd.failOnViolation=false",
    "-Dspotbugs.failOnError=false",
)
_TEST_SUFFIXES = ("Test", "Tests", "IT", "TestCase")
_SKIPPED_DIRECTORIES = frozenset({"target", "build", ".mvn", ".gradle"})


def find_maven() -> tuple[str, ...]:
    """Maven as the platform would start it: on Windows the launcher is ``mvn.cmd``, and a process
    cannot be started from the bare name ``mvn``."""
    found = locate_in_path("mvn")
    return (str(found),) if found else ("mvn",)


def _java() -> str:
    """The JDK's launcher, which runs the probe's source file: the JDK Maven runs with (its
    ``JAVA_HOME``), else the first ``java`` on the PATH."""
    home = os.environ.get("JAVA_HOME")
    for name in ("java.exe", "java"):
        if home and (Path(home) / "bin" / name).is_file():
            return str(Path(home) / "bin" / name)
    found = locate_in_path("java")
    return str(found) if found else "java"


def _pom(root: Path) -> str | None:
    try:
        return (root / MANIFEST).read_text(encoding="utf-8")
    except OSError:
        return None


class JavaAdapter:
    contract_version = CONTRACT_VERSION
    language = "java"
    dependency_ecosystem = "Maven"  # the registry of its manifests
    grammar = "java"
    # what switches off the compiler's warnings, SpotBugs, PMD, Checkstyle and Spotless
    suppressions = (
        r"@Suppress(?:FB)?Warnings",
        r"NOPMD",
        r"CHECKSTYLE[:.]\s*OFF",
        r"spotless:off",
    )
    capabilities = frozenset(
        {
            LanguageCapability.COVERAGE,
            LanguageCapability.STRUCTURAL_METERS,
            LanguageCapability.TEST_FILTER_BY_TEST,
            LanguageCapability.TEST_LINES,
        }
    )

    def __init__(
        self,
        *,
        maven: tuple[str, ...] | None = None,
        gradle: tuple[str, ...] | None = None,
        cache_dir: Path | None = None,
        google_java_format: tuple[str, ...] | None = None,
        pmd: Path | None = None,
        pit: Path | None = None,
    ) -> None:
        self._maven = maven or find_maven()
        self._gradle = gradle
        self._cache = cache_dir or probe.default_cache_dir()
        self._formatter = google_java_format  # the Forja's own, for a project that declares none
        self._pmd = pmd  # the folder of the Forja's own PMD
        self._pit = pit  # the folder of the jars of the Forja's own PIT
        self._uses_gradle = False  # what ``detect`` last found: ``tool_info`` has no root
        # the mutants of a Gradle project need PIT: without it the adapter does not offer them
        if pit is not None:
            self.capabilities = type(self).capabilities | {LanguageCapability.MUTATION}

    def mutation_tool(self, root: Path) -> str | None:
        """The tool that makes and runs the mutants of the project at ``root``, by the name the
        manifest of tools gives it: PIT for a project Gradle builds, whether it is installed or
        not, since without it nothing else runs those mutants. ``None`` for a project Maven
        builds, whose mutants the engine of the Forja still makes."""
        if (root / MANIFEST).is_file() or gradle.manifest(root) is None:
            return None
        return pit.TOOL

    # -- finding and classifying ---------------------------------------------------------------

    def detect(self, root: Path) -> Detection | None:
        if (root / MANIFEST).is_file():
            self._uses_gradle = False
            probe = VersionProbe(self._plan(root, (*self._maven, "-v")), _MAVEN_VERSION)
            return Detection("java", (".",), (MANIFEST,), probe)
        manifest = next((m for m in gradle.MANIFESTS if (root / m).is_file()), None)
        if manifest is None:
            return None
        self._uses_gradle = True
        probe = VersionProbe(self._plan(root, (*self._gradle_for(root), "-v")), gradle.VERSION)
        return Detection("java", (".",), (manifest,), probe)

    def _gradle_for(self, root: Path) -> tuple[str, ...]:
        return self._gradle or gradle.find_gradle(root)

    def selector(self, test_id: str) -> str:
        """The method that runs the test a report gives as ``test_id``: a case is its method."""
        return selection.selector(test_id)

    def owns_test(self, test_id: str, path: str, text: str) -> bool:
        """The ids (``pkg.Class.method``) do not carry the file: its class and method are in it."""
        names = dotted_names(test_id)
        return names is not None and all(says(text, name) for name in names)

    def declared_dependencies(self, path: str, text: str) -> frozenset[str] | None:
        """The packages a manifest declares; ``None`` when ``path`` is not one of this
        language's manifests, ``ValueError`` when it is one that cannot be read."""
        return declared_dependencies(path, text)

    def unmeasurable(self, operation: Operation, root: Path) -> str | None:
        """Why ``operation`` cannot measure the project at ``root``, or ``None`` when it can. A
        project that declares no formatter or no linter is measured by the tool the Forja
        installs: without it the code was not checked, which is not the same as having nothing
        to show."""
        if not self._left_to_the_forja(operation, root):
            return None
        if operation is Operation.FORMAT and self._formatter is None:
            return f"{own.FORMATTER} is not installed (forja instalar installs it)"
        if operation is Operation.LINT and self._pmd is None:
            return f"{own.LINTER} is not installed (forja instalar installs it)"
        return None

    @staticmethod
    def _left_to_the_forja(operation: Operation, root: Path | None) -> bool:
        """Whether the project at ``root`` declares no tool of its own for ``operation`` (format
        or lint), which leaves it to the Forja's. A root without a build file is no project."""
        if root is None or operation not in (Operation.FORMAT, Operation.LINT):
            return False
        pom = _pom(root)
        if pom is not None:
            if operation is Operation.FORMAT:
                return "spotless-maven-plugin" not in pom
            return not JavaAdapter._linters(pom)
        build = gradle.manifest(root)
        if build is None:
            return False
        if operation is Operation.FORMAT:
            return not gradle.declares_spotless(build)
        return not gradle.linter_tasks(build)

    def classify(self, path: str) -> FileClass | None:
        parts = path.replace("\\", "/").split("/")
        name, directories = parts[-1], parts[:-1]
        if not name.endswith(".java") or _SKIPPED_DIRECTORIES & set(directories):
            return None
        stem = name.removesuffix(".java")
        in_tests = ("src", "test") in zip(directories, directories[1:], strict=False)
        if in_tests or stem.endswith(_TEST_SUFFIXES) or stem.startswith("Test"):
            return FileClass.TEST
        return FileClass.PRODUCTION

    # -- commands ----------------------------------------------------------------------------

    def tool_info(self, operation: Operation) -> ToolInfo | NotSupported:
        if self._uses_gradle:
            return self._gradle_info(operation)
        maven = VersionProbe(self._plan(Path("."), (*self._maven, "-v")), _MAVEN_VERSION)
        match operation:
            case Operation.FORMAT:
                return ToolInfo("spotless", maven, "maven", maven)
            case Operation.LINT:
                return ToolInfo("checkstyle, pmd, spotbugs", maven, "maven", maven)
            case Operation.BUILD | Operation.TEST | Operation.TEST_LINES:
                return ToolInfo("maven", maven, "maven", maven)
            case Operation.COVERAGE:
                return ToolInfo("jacoco", maven, "maven", maven)
        return NotSupported(operation.value, "the Java adapter does not offer it")

    def _gradle_info(self, operation: Operation) -> ToolInfo | NotSupported:
        tool = self._gradle_for(Path("."))
        probe = VersionProbe(self._plan(Path("."), (*tool, "-v")), gradle.VERSION)
        match operation:
            case Operation.FORMAT:
                return ToolInfo("spotless", probe, "gradle", probe)
            case Operation.LINT:
                return ToolInfo("checkstyle, pmd, spotbugs", probe, "gradle", probe)
            case Operation.BUILD | Operation.TEST | Operation.TEST_LINES:
                return ToolInfo("gradle", probe, "gradle", probe)
            case Operation.COVERAGE:
                return ToolInfo("jacoco", probe, "gradle", probe)
        return NotSupported(operation.value, "the Java adapter does not offer it")

    def plan(self, operation: Operation, request: OperationRequest) -> CommandPlan | NotSupported:
        pom = _pom(request.root)
        if pom is None:
            return self._plan_gradle(operation, request)
        mvn = (*self._maven, *_BASE)
        match operation:
            case Operation.FORMAT if "spotless-maven-plugin" in pom:
                if len(request.files) > 1 and self._through_cmd():
                    return NotSupported(
                        operation.value, "cmd.exe would misread the pattern for several files"
                    )
                goal = "spotless:check" if request.check_only else "spotless:apply"
                argv = (*mvn, goal, *self._only(request.files))
            case Operation.LINT if self._linters(pom):
                argv = (*mvn, "clean", "compile", *self._linters(pom), *_NO_FAILURE)
            case Operation.BUILD:
                argv = (*mvn, "clean", "test-compile")
            case Operation.TEST if request.test_files:
                return NotSupported(operation.value, "filtering the tests by file is not offered")
            case Operation.TEST:
                # mutant after mutant in one copy, as the mutator runs them: the compiler sees
                # the file that changed, and no report of an earlier run is read
                goals = ("test",) if request.rerun else ("clean", "test")
                return self._maven_tests(
                    operation, request, goals, selected=request.tests, stop=request.rerun
                )
            case Operation.TEST_LINES:
                return self._maven_tests(
                    operation,
                    request,
                    ("clean", f"{JACOCO}:prepare-agent", "test"),
                    lines=True,
                )
            case Operation.COVERAGE if request.tests or request.test_files:
                return NotSupported(operation.value, "filtering the tests is not offered")
            case Operation.COVERAGE:
                argv = (
                    *mvn,
                    "clean",
                    f"{JACOCO}:prepare-agent",
                    "test",
                    f"{JACOCO}:report",
                )
            case Operation.FORMAT | Operation.LINT:
                return self._own(operation, request, CONFIG_FILES)
            case _:
                return NotSupported(operation.value, "the Java adapter does not offer it")
        return self._plan(request.root, argv, config_files=CONFIG_FILES)

    def _plan_gradle(
        self, operation: Operation, request: OperationRequest
    ) -> CommandPlan | NotSupported:
        build = gradle.manifest(request.root)
        if build is None:
            return NotSupported(operation.value, "the root has no pom.xml or build.gradle")
        tool = self._gradle_for(request.root)
        tasks = gradle.linter_tasks(build)
        match operation:
            case Operation.FORMAT if gradle.declares_spotless(build):
                argv = gradle.format_argv(tool, request.root, request.files, request.check_only)
            case Operation.LINT if tasks:
                argv = gradle.lint_argv(tool, tasks)
            case Operation.BUILD:
                argv = gradle.build_argv(tool)
            case Operation.TEST if request.test_files:
                return NotSupported(operation.value, "filtering the tests by file is not offered")
            case Operation.TEST if request.tests:
                # only an engine that ran the mutants ever asked for the tests of a line, and the
                # mutants of a project Gradle builds are run by PIT, which chooses the tests itself
                return NotSupported(operation.value, "filtering the tests is not offered")
            case Operation.TEST:
                argv = gradle.test_argv(tool)
            case Operation.COVERAGE if request.tests or request.test_files:
                return NotSupported(operation.value, "filtering the tests is not offered")
            case Operation.COVERAGE:
                argv = gradle.coverage_argv(tool)
            case Operation.MUTATION:
                planned = self._mutation(request, tool)
                if isinstance(planned, NotSupported):
                    return planned
                argv = planned
            case Operation.FORMAT | Operation.LINT:
                return self._own(operation, request, gradle.CONFIG_FILES)
            case _:
                return NotSupported(operation.value, "the Java adapter does not offer it")
        if not fits_command_line(argv):
            return NotSupported(operation.value, "the command line would not take these names")
        env = JAVA_ENVIRONMENT | gradle.ENVIRONMENT
        return CommandPlan(
            argv,
            request.root,
            env_allow=env,
            env_set={"NO_COLOR": "1"},
            config_files=gradle.CONFIG_FILES,
        )

    def _mutation(
        self, request: OperationRequest, tool: tuple[str, ...]
    ) -> tuple[str, ...] | NotSupported:
        """PIT through the build of the project, in the directory whoever runs it has made a
        copy for. It is told the classes of the files of ``lines``: it has no way to be told
        lines, and runs every mutant of those classes."""
        if request.incremental:
            return NotSupported("mutation", "no incremental mutation")
        if self._pit is None:
            return NotSupported("mutation", "PIT is not installed (forja instalar)")
        if not request.lines:
            return NotSupported("mutation", "no lines to mutate")
        classes = pit.classes(request.root, (file for file, _, _ in request.lines))
        if classes is None:
            return NotSupported("mutation", "a file that cannot be read as the file of a class")
        threads = request.workers or os.cpu_count() or 1
        return gradle.mutation_argv(tool, self._pit, classes, threads)

    def _maven_tests(
        self,
        operation: Operation,
        request: OperationRequest,
        goals: tuple[str, ...],
        *,
        selected: tuple[str, ...] = (),
        stop: bool = False,
        lines: bool = False,
    ) -> CommandPlan | NotSupported:
        """Maven's test run. The probe is compiled by the launcher, which runs Maven itself, so it
        goes first; without the probe's jars (no test has run in this repository yet) a run keeps
        its filter but not its order, its stop or its lines."""
        if selected and not selection.all_methods(selected):
            return NotSupported(operation.value, "the test ids are not methods")
        classpath = probe.classpath(Path.home() / ".m2" / "repository")
        if lines and classpath is None:
            return NotSupported(
                operation.value, "the probe's jars are not in the Maven repository yet"
            )
        flags: list[str] = []
        if selected:
            flags.append(f"-Dtest={selection.maven_filter(selected)}")
        if classpath is not None and (selected or stop or lines):
            flags.append("-Djunit.jupiter.extensions.autodetection.enabled=true")
            flags.extend(selection.order_arguments(selected) if selected else ())
            flags.extend(("-Dforja.parada=1",) if stop else ())
            flags.extend((f"-Dforja.execdir={probe.EXECUTIONS}",) if lines else ())
        argv: tuple[str, ...] = (*self._maven, *_BASE, *goals, *flags)
        env: dict[str, str] = {"NO_COLOR": "1"}
        if classpath is not None and (selected or stop or lines):
            mode = "linhas" if lines else "testar"
            launcher = (_java(), str(probe.LAUNCHER), str(probe.SOURCES), mode, str(self._cache))
            argv = (*launcher, *argv)
            env["FORJA_PROBE_CLASSPATH"] = classpath
        if not fits_command_line(argv):
            return NotSupported(operation.value, "the command line would not take these tests")
        return CommandPlan(
            argv,
            request.root,
            env_allow=JAVA_ENVIRONMENT,
            env_set=env,
            config_files=CONFIG_FILES,
        )

    def _own(
        self, operation: Operation, request: OperationRequest, config_files: tuple[str, ...]
    ) -> CommandPlan | NotSupported:
        """The project declares no tool for this: the Forja's own formatter or linter, the same
        command under Maven and under Gradle."""
        lists = self._cache / "lists"
        if operation is Operation.LINT:
            if self._pmd is None:
                return NotSupported(
                    operation.value, f"the project declares no linter and {own.LINTER} is missing"
                )
            argv = own.lint_argv(_java(), self._pmd, request.files, lists)
            return self._plan(request.root, argv, config_files=config_files)
        if self._formatter is None:
            return NotSupported(
                operation.value, f"the project declares no formatter and {own.FORMATTER} is missing"
            )
        files = request.files or own.sources(request.root, _SKIPPED_DIRECTORIES)
        if not files:
            return NotSupported(operation.value, "the project has no Java file to format")
        planned = own.format_argv(
            self._formatter, files, check_only=request.check_only, lists=lists
        )
        if planned is None:
            return NotSupported(operation.value, "the command line would not take these files")
        return self._plan(request.root, planned, config_files=config_files)

    def _through_cmd(self) -> bool:
        return Path(self._maven[0]).suffix.lower() in {".cmd", ".bat"}

    @staticmethod
    def _linters(pom: str) -> tuple[str, ...]:
        goals = (
            ("maven-checkstyle-plugin", "checkstyle:check"),
            ("maven-pmd-plugin", "pmd:check"),
            ("spotbugs-maven-plugin", "spotbugs:check"),
        )
        return tuple(goal for plugin, goal in goals if plugin in pom)

    @staticmethod
    def _only(files: tuple[str, ...]) -> tuple[str, ...]:
        """Spotless takes a regular expression that is matched against the whole path."""
        if not files:
            return ()
        names = "|".join(
            re.escape(name.replace("\\", "/")).replace("/", "[/\\\\]") for name in files
        )
        return (f"-DspotlessFiles=.*[/\\\\]({names})",)

    def report(self, operation: Operation) -> ReportSpec | NotSupported:
        if operation is Operation.COVERAGE:
            path = gradle.COVERAGE_REPORT if self._uses_gradle else COVERAGE_REPORT
            return ReportSpec(ReportFormat.JACOCO_XML, path, SOURCE_ROOTS)
        if operation is Operation.TEST_LINES:
            return ReportSpec(ReportFormat.TEST_LINES_JSON, probe.LINES_JSON, SOURCE_ROOTS)
        if operation is Operation.MUTATION and self._pit is not None:
            return ReportSpec(ReportFormat.PIT_XML, pit.REPORT, SOURCE_ROOTS)
        return NotSupported(operation.value, "the Java adapter writes no such report")

    @staticmethod
    def _plan(root: Path, argv: tuple[str, ...], config_files: tuple[str, ...] = ()) -> CommandPlan:
        return CommandPlan(
            argv,
            root,
            env_allow=JAVA_ENVIRONMENT,
            env_set={"NO_COLOR": "1"},
            config_files=config_files,
        )

    # -- reading what they print ---------------------------------------------------------------

    def parse(self, operation: Operation, output: ToolOutput) -> ParseResult:
        gradle_run = self._uses_gradle
        own_tool = self._left_to_the_forja(operation, output.root)
        match operation:
            case Operation.FORMAT if own_tool:
                return parsers.parse_own_format(output)
            case Operation.LINT if own_tool:
                return parsers.parse_own_lint(output, _SKIPPED_DIRECTORIES)
            case Operation.FORMAT:
                return parsers.parse_format(output, gradle=gradle_run)
            case Operation.LINT:
                return parsers.parse_lint(output, gradle=gradle_run)
            case Operation.BUILD:
                return parsers.parse_build(output, gradle=gradle_run)
            case Operation.TEST:
                return parsers.parse_tests(output, gradle=gradle_run)
        return Unparseable(f"the Java adapter does not read {operation.value} output")

    def progress_parser(self, operation: Operation) -> ProgressParser | None:
        return None

    def template(self, name: str) -> ProjectTemplate:
        return template(name)
