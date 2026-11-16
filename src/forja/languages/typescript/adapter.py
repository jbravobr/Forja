"""The JavaScript/TypeScript adapter: Prettier for format, ESLint for lint, ``tsc`` for build, and
Vitest or Jest (whichever the project depends on) for tests and coverage (istanbul JSON).

It only describes commands and reads their output; the core runs them. Every tool is the one the
project installed in its own ``node_modules``, started through ``node``. Two have a stand-in: a
project that does not depend on Prettier is formatted by the one the Forja installs, and one that
does not depend on ESLint is checked by the Forja's, with the rules ESLint itself recommends
(``own``). Format and lint are measured in every project, as they are in every other language;
without the Forja's tool the adapter says the operation cannot be measured (``unmeasurable``),
which the check answers as inconclusive. The compiler and the test runner are the project's
alone: without them their operations are not supported, and nothing pretends otherwise.

The mutants are another matter. In a project that runs Jest they are made and run by StrykerJS,
which the Forja installs in its own folder and no project has to depend on: it is handed the
lines of the attempt and a configuration that is the Forja's (``stryker_forja.config.mjs``), and
the project is left as it was. In a project that runs Vitest the engine of the Forja still runs
them.

A project without ``tsconfig.json`` is plain JavaScript. It has no compiler, and its build is the
syntax check of Node itself, file by file (``js_syntax.cjs``), as ``compileall`` is Python's.
"""

import json
import os
import re
from collections.abc import Mapping, Sequence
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
from forja.core.reports import MUTATION_DIRECTORY, TEST_LINES_DIRECTORY, ReportFormat, ReportSpec
from forja.languages.typescript import own, parsers
from forja.languages.typescript.manifest import declared_dependencies
from forja.languages.typescript.template import template

MANIFEST = "package.json"
TSCONFIG = "tsconfig.json"
CONFIG_FILES = (
    MANIFEST,
    TSCONFIG,
    "package-lock.json",
    "eslint.config.js",
    "eslint.config.mjs",
    "eslint.config.cjs",
    "eslint.config.ts",
    ".prettierrc",
    ".prettierrc.json",
    ".prettierrc.js",
    "prettier.config.js",
    "vitest.config.ts",
    "vitest.config.js",
    "vitest.config.mts",
    "jest.config.ts",
    "jest.config.js",
    "jest.config.cjs",
)
# Both runners write ``coverage-final.json`` in the report directory they are given.
COVERAGE_DIRECTORY = ".forja-coverage"
COVERAGE_REPORT = f"{COVERAGE_DIRECTORY}/coverage-final.json"
# The tests of each line are written by the Forja's own pieces, in the same directory the core
# clears after reading them.
TEST_LINES_REPORT = f"{TEST_LINES_DIRECTORY}/linhas.json"
ESLINT_FORMATTER = str(Path(__file__).with_name("eslint_formatter.cjs"))
JEST_REPORTER = str(Path(__file__).with_name("jest_reporter.cjs"))
STRYKER_CONFIG = str(Path(__file__).with_name("stryker_forja.config.mjs"))
MUTATION_REPORT = f"{MUTATION_DIRECTORY}/mutation.json"
MUTATION_TOOL = "stryker-js"  # the name the manifest of tools gives it
# where the script of StrykerJS is, inside the folder of its packages
_STRYKER_SCRIPT = ("@stryker-mutator", "core", "bin", "stryker.js")
JS_SYNTAX = str(Path(__file__).with_name("js_syntax.cjs"))
VITEST_CONFIG = str(Path(__file__).with_name("vitest_forja.config.mjs"))
VITEST_LINES = str(Path(__file__).with_name("vitest_linhas.mjs"))
_VERSION = r"(\d+\.\d+\.\d+\S*)"
_NODE_VERSION = r"v(\d+\.\d+\.\d+\S*)"
# Where the package's own command-line script lives, relative to the project's root.
PRETTIER = "node_modules/prettier/bin/prettier.cjs"
ESLINT = "node_modules/eslint/bin/eslint.js"
TSC = "node_modules/typescript/bin/tsc"
VITEST = "node_modules/vitest/vitest.mjs"
JEST = "node_modules/jest/bin/jest.js"
RUNNERS = frozenset({"vitest", "jest"})  # the packages of the test runners this adapter starts
NODE_ENVIRONMENT = frozenset({"LOCALAPPDATA", "APPDATA", "NODE_PATH"})
_SCRIPT_SUFFIXES = (".ts", ".tsx", ".mts", ".cts", ".js", ".jsx", ".mjs", ".cjs")
_TEST_NAME = re.compile(r"\.(test|spec)\.[cm]?[jt]sx?$")
_FIXTURE_DIRECTORIES = frozenset({"__fixtures__", "__mocks__", "fixtures", "testdata"})
_SKIPPED_DIRECTORIES = frozenset({"node_modules", "dist", "build", "coverage"})
# between a test's file and its name, in the ids of the TAP reports
_TEST_SEPARATOR = " > "
_REGEX_SPECIAL = re.compile(r"[.*+?^${}()|\[\]\\]")
# What makes StrykerJS read the name of a file as a pattern, which it refuses beside a run of
# lines (and an escaped name matches no file at all). A parenthesis alone does not: only after
# one of the signs of an extended pattern.
_GLOB_CHARACTERS = frozenset("*?[]{}!")
_GLOB_GROUPS = ("+(", "@(")


def _reads_as_pattern(file: str) -> bool:
    return bool(set(file) & _GLOB_CHARACTERS) or any(group in file for group in _GLOB_GROUPS)


def _dependencies(root: Path) -> frozenset[str]:
    """The packages ``package.json`` depends on; none if it is missing or not what it should be."""
    try:
        document = json.loads((root / MANIFEST).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return frozenset()
    names: set[str] = set()
    for key in ("dependencies", "devDependencies"):
        section = document.get(key) if isinstance(document, dict) else None
        if isinstance(section, dict):
            names.update(str(name) for name in section)
    return frozenset(names)


def is_project(root: Path) -> bool:
    """Whether the directory holds a project of this adapter: a ``package.json`` beside a
    ``tsconfig.json`` (TypeScript) or, without one, a ``package.json`` that depends on a test
    runner (JavaScript). A ``package.json`` with neither is the manifest of a repository's
    tooling: nothing in it could be built or tested."""
    if not (root / MANIFEST).is_file():
        return False
    return (root / TSCONFIG).is_file() or bool(_dependencies(root) & RUNNERS)


def find_stryker(environ: Mapping[str, str] | None = None) -> str | None:
    """The script of the StrykerJS the Forja installed, or ``None`` when there is none. The folder
    of the script is on the PATH the Forja hands its children, as the folder of every tool it
    installs. A ``stryker`` the user installed is not looked for: it may be of another version,
    and have no runner of Jest beside it."""
    path = (environ or {}).get("PATH")
    for directory in (os.environ.get("PATH", "") if path is None else path).split(os.pathsep):
        script = Path(directory) / _STRYKER_SCRIPT[-1]
        # as ``locate_in_path``, never a folder that is not named whole
        if os.path.isabs(directory) and script.parts[-4:] == _STRYKER_SCRIPT and script.is_file():
            return str(script)
    return None


def _split_test_id(test_id: str) -> tuple[str, str] | None:
    """The file and the name of a test id (``file > describe > test``); ``None`` without a file."""
    file, separator, name = test_id.partition(_TEST_SEPARATOR)
    return (file, name) if separator and file and name else None


def _pattern(names: Sequence[str]) -> str:
    """An anchored regular expression for the names. A reporter may have collapsed the whitespace
    of a name, so every run of spaces matches any run of spaces."""
    alternatives = []
    for name in names:
        parts = [_REGEX_SPECIAL.sub(r"\\\g<0>", part) for part in re.split(r"\s+", name)]
        alternatives.append(r"\s+".join(parts))
    return "^(?:" + "|".join(alternatives) + ")$"


class TypeScriptAdapter:
    contract_version = CONTRACT_VERSION
    language = "typescript"
    dependency_ecosystem = "npm"  # the registry of its manifests
    grammar = "typescript"
    # what switches off the linter, the compiler, the formatter and the coverage in a file
    suppressions = (
        r"eslint-disable",
        r"@ts-(?:ignore|nocheck|expect-error)",
        r"prettier-ignore",
        r"(?:istanbul|c8|v8)\s+ignore",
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
        node: tuple[str, ...] = ("node",),
        stryker: str | None = None,
        prettier: Path | None = None,
        eslint: tuple[Path, Path] | None = None,
    ) -> None:
        self._node = node
        self._stryker = stryker
        self._prettier = prettier  # the Forja's own script, for a project that has none
        self._eslint = eslint  # the Forja's own script, and the rules that go with it
        # the mutants need StrykerJS: without it the adapter does not offer to run them
        if stryker is not None:
            self.capabilities = type(self).capabilities | {LanguageCapability.MUTATION}

    def mutation_tool(self, root: Path) -> str | None:
        """The tool that makes and runs the mutants of the project at ``root``, by the name the
        manifest of tools gives it; ``None`` where the engine of the Forja runs them. StrykerJS
        for a project that runs Jest, whether it is installed or not: without it nothing else
        runs those mutants."""
        dependencies = _dependencies(root)
        return MUTATION_TOOL if "jest" in dependencies and "vitest" not in dependencies else None

    # -- finding and classifying ---------------------------------------------------------------

    def detect(self, root: Path) -> Detection | None:
        """TypeScript when a ``tsconfig.json`` sits beside the ``package.json``; without one,
        JavaScript, if the package depends on a test runner."""
        if not is_project(root):
            return None
        manifests = (MANIFEST, TSCONFIG) if (root / TSCONFIG).is_file() else (MANIFEST,)
        probe = VersionProbe(self._plan(root, (*self._node, "--version")), _NODE_VERSION)
        return Detection("typescript", (".",), manifests, probe)

    def owns_test(self, test_id: str, path: str, text: str) -> bool:
        """The ids are ``file > suite > test`` with the file relative to the runner's root, which
        may be a folder below the repository's; a file that did not load is its own id."""
        head = test_id.split(" > ")[0].replace("\\", "/")
        where = path.replace("\\", "/")
        return bool(head) and (where == head or where.endswith("/" + head))

    def declared_dependencies(self, path: str, text: str) -> frozenset[str] | None:
        """The packages a manifest declares; ``None`` when ``path`` is not one of this
        language's manifests, ``ValueError`` when it is one that cannot be read."""
        return declared_dependencies(path, text)

    def unmeasurable(self, operation: Operation, root: Path) -> str | None:
        """Why ``operation`` cannot measure the project at ``root``, or ``None`` when it can. A
        project that depends on no formatter or on no linter is measured by the one the Forja
        installs: without it the code was not checked, which is not the same as having nothing
        to show."""
        if not is_project(root):
            return None
        dependencies = _dependencies(root)
        if operation is Operation.FORMAT and own.PRETTIER not in dependencies:
            missing = own.PRETTIER if self._prettier is None else None
        elif operation is Operation.LINT and own.ESLINT not in dependencies:
            missing = own.ESLINT if self._eslint is None else None
        else:
            missing = None
        return f"{missing} is not installed (forja instalar installs it)" if missing else None

    def classify(self, path: str) -> FileClass | None:
        parts = path.replace("\\", "/").split("/")
        name, directories = parts[-1], frozenset(parts[:-1])
        if not name.endswith(_SCRIPT_SUFFIXES) or directories & _SKIPPED_DIRECTORIES:
            return None
        if ".config." in name:  # eslint.config.js, vitest.config.ts: the tools' own settings
            return None
        if directories & _FIXTURE_DIRECTORIES:
            return FileClass.FIXTURE
        if _TEST_NAME.search(name) or "__tests__" in directories:
            return FileClass.TEST
        return FileClass.PRODUCTION

    # -- commands ----------------------------------------------------------------------------

    def tool_info(self, operation: Operation) -> ToolInfo | NotSupported:
        here = Path(".")
        node = VersionProbe(self._plan(here, (*self._node, "--version")), _NODE_VERSION)
        match operation:
            case Operation.FORMAT:
                return self._info("prettier", PRETTIER, node)
            case Operation.LINT | Operation.LINT_FIX:
                return self._info("eslint", ESLINT, node)
            case Operation.BUILD:
                return self._info("tsc", TSC, node)
            case Operation.TEST | Operation.COVERAGE | Operation.TEST_LINES:
                return ToolInfo("vitest or jest", node, "node", node)
            case Operation.MUTATION if self._stryker is not None:
                version = (*self._node, self._stryker, "--version")
                probe = VersionProbe(self._plan(here, version), _VERSION)
                return ToolInfo(MUTATION_TOOL, probe, "node", node)
        return NotSupported(operation.value, "the JavaScript adapter does not offer it")

    def _info(self, name: str, script: str, node: VersionProbe) -> ToolInfo:
        probe = VersionProbe(self._plan(Path("."), (*self._node, script, "--version")), _VERSION)
        return ToolInfo(name, probe, "node", node)

    def plan(self, operation: Operation, request: OperationRequest) -> CommandPlan | NotSupported:
        dependencies = _dependencies(request.root)
        targets = request.files or (".",)
        node = self._node
        match operation:
            case Operation.FORMAT if "prettier" in dependencies:
                write = () if request.check_only else ("--write",)
                argv = (*node, PRETTIER, "-l", *write, "--", *targets)
            case Operation.FORMAT if self._prettier is not None:
                write = () if request.check_only else ("--write",)
                sources = request.files or own.SOURCES
                argv = (*node, str(self._prettier), "-l", *write, "--", *sources)
            case Operation.LINT | Operation.LINT_FIX if "eslint" in dependencies:
                fix = ("--fix",) if operation is Operation.LINT_FIX else ()
                argv = (*node, ESLINT, "-f", ESLINT_FORMATTER, *fix, "--", *targets)
            case Operation.LINT | Operation.LINT_FIX if self._eslint is not None:
                script, rules = self._eslint
                fix = ("--fix",) if operation is Operation.LINT_FIX else ()
                settings = ("--config", str(rules), "-f", ESLINT_FORMATTER)
                argv = (*node, str(script), *settings, *fix, "--", *targets)
            case Operation.BUILD if not (request.root / TSCONFIG).is_file():
                # plain JavaScript has nothing ``tsc`` could read: Node checks each file's syntax
                argv = (*node, JS_SYNTAX, *sorted(_SKIPPED_DIRECTORIES))
            case Operation.BUILD if "typescript" in dependencies:
                argv = (*node, TSC, "--noEmit", "--pretty", "false", "-p", ".")
            case Operation.TEST | Operation.COVERAGE if request.test_files:
                return NotSupported(operation.value, "filtering the tests by file is not offered")
            case Operation.COVERAGE if request.tests:
                return NotSupported(operation.value, "filtering the tests is not offered")
            case Operation.TEST if request.tests:
                return self._filtered(request.root, request.tests, request.rerun, dependencies)
            case Operation.TEST | Operation.COVERAGE:
                runner = self._runner(operation, dependencies, request.rerun)
                if isinstance(runner, NotSupported):
                    return runner
                argv = runner
            case Operation.TEST_LINES:
                lines = self._test_lines(dependencies)
                if isinstance(lines, NotSupported):
                    return lines
                argv = lines
            case Operation.MUTATION:
                return self._mutation(request)
            case Operation.FORMAT:
                return NotSupported(
                    operation.value, f"the project has no formatter and {own.PRETTIER} is missing"
                )
            case Operation.LINT | Operation.LINT_FIX:
                return NotSupported(
                    operation.value, f"the project has no linter and {own.ESLINT} is missing"
                )
            case Operation.BUILD:
                return NotSupported(operation.value, "the project does not depend on that tool")
            case _:
                return NotSupported(operation.value, "the JavaScript adapter does not offer it")
        return self._plan(request.root, argv, config_files=CONFIG_FILES)

    def _runner(
        self, operation: Operation, dependencies: frozenset[str], rerun: bool
    ) -> tuple[str, ...] | NotSupported:
        coverage = operation is Operation.COVERAGE
        if "vitest" in dependencies:
            extra = (
                (
                    "--coverage.enabled",
                    "--coverage.reporter=json",
                    f"--coverage.reportsDirectory={COVERAGE_DIRECTORY}",
                )
                if coverage
                else ()
            )
            stop = ("--bail=1",) if rerun and not coverage else ()
            return (*self._node, VITEST, "run", "--reporter=tap-flat", *extra, *stop)
        if "jest" in dependencies:
            extra = (
                (
                    "--coverage",
                    "--coverageReporters=json",
                    f"--coverageDirectory={COVERAGE_DIRECTORY}",
                )
                if coverage
                else ()
            )
            stop = ("--bail",) if rerun and not coverage else ()
            return (*self._node, JEST, f"--reporters={JEST_REPORTER}", *extra, *stop)
        return NotSupported(operation.value, "the project depends on neither vitest nor jest")

    def _filtered(
        self, root: Path, tests: tuple[str, ...], rerun: bool, dependencies: frozenset[str]
    ) -> CommandPlan | NotSupported:
        """The tests asked for, in series, one file's tests after another in the order of the ids.
        The name pattern also takes a same-named test of another file asked for: a superset of the
        tests asked, never a subset."""
        if "vitest" not in dependencies:
            # the tests of a line were only ever asked for by the engine that ran the mutants,
            # and the mutants of a project of Jest are run by StrykerJS, which chooses them itself
            return NotSupported("test", "filtering the tests is offered with vitest only")
        split = [_split_test_id(test) for test in tests]
        if any(part is None for part in split):
            return NotSupported("test", "a test id without its file")
        pairs = [part for part in split if part is not None]
        files = tuple(dict.fromkeys(file for file, _ in pairs))
        names = tuple(dict.fromkeys(name for _, name in pairs))
        if any(file.startswith("-") for file in files):
            # the files go as arguments: one named like an option would be read as one
            return NotSupported("test", "a test file named like an option")
        stop = ("--bail=1",) if rerun else ()
        argv = (
            *self._node,
            VITEST,
            "run",
            *files,
            "-t",
            _pattern(names),
            "--reporter=tap-flat",
            "--no-file-parallelism",
            f"--config={VITEST_CONFIG}",
            *stop,
        )
        if not fits_command_line(argv):
            return NotSupported("test", "more tests than fit in one command")
        return self._plan(root, argv, config_files=CONFIG_FILES, order=",".join(files))

    def _test_lines(self, dependencies: frozenset[str]) -> tuple[str, ...] | NotSupported:
        if "vitest" in dependencies:
            return (*self._node, VITEST_LINES)
        return NotSupported("test_lines", "the tests of each line are offered with vitest only")

    def _mutation(self, request: OperationRequest) -> CommandPlan | NotSupported:
        """StrykerJS in the directory of the project, which whoever runs it has made a copy for:
        the files are changed where they are and put back when it ends. With ``lines``, only the
        mutants inside them are made; without, the ones of the files StrykerJS takes for the code
        of a project."""
        if request.incremental:
            return NotSupported("mutation", "no incremental mutation")
        if self.mutation_tool(request.root) is None:
            return NotSupported("mutation", "no tool runs the mutants of this project")
        if self._stryker is None:
            return NotSupported("mutation", "StrykerJS is not installed (forja instalar)")
        if any(_reads_as_pattern(file) for file, _, _ in request.lines):
            return NotSupported("mutation", "a file whose name StrykerJS would read as a pattern")
        env = {"FORJA_MUTATION_REPORT": MUTATION_REPORT}
        if request.lines:
            mutate = [f"{file}:{first}-{last}" for file, first, last in request.lines]
            env["FORJA_MUTATE"] = json.dumps(mutate)
        if request.scratch is not None:
            env["FORJA_MUTATION_SCRATCH"] = str(request.scratch)
        if request.workers is not None:
            env["FORJA_MUTATION_WORKERS"] = str(request.workers)
        argv = (*self._node, self._stryker, "run", STRYKER_CONFIG)
        return self._plan(request.root, argv, config_files=CONFIG_FILES, extra=env)

    def report(self, operation: Operation) -> ReportSpec | NotSupported:
        if operation is Operation.COVERAGE:
            return ReportSpec(ReportFormat.ISTANBUL_JSON, COVERAGE_REPORT)
        if operation is Operation.TEST_LINES:
            return ReportSpec(ReportFormat.TEST_LINES_JSON, TEST_LINES_REPORT)
        if operation is Operation.MUTATION and self._stryker is not None:
            return ReportSpec(ReportFormat.MUTATION_ELEMENTS_JSON, MUTATION_REPORT)
        return NotSupported(operation.value, "the JavaScript adapter writes no such report")

    @staticmethod
    def _plan(
        root: Path,
        argv: tuple[str, ...],
        config_files: tuple[str, ...] = (),
        order: str | None = None,
        extra: Mapping[str, str] | None = None,
    ) -> CommandPlan:
        env: dict[str, str] = {"NO_COLOR": "1", **(extra or {})}
        if order is not None:
            env["FORJA_FILE_ORDER"] = order  # read by the sequencers, which order the files
        return CommandPlan(
            argv,
            root,
            env_allow=NODE_ENVIRONMENT,
            env_set=env,
            config_files=config_files,
        )

    # -- reading what they print ---------------------------------------------------------------

    def parse(self, operation: Operation, output: ToolOutput) -> ParseResult:
        match operation:
            case Operation.FORMAT:
                return parsers.parse_format(output)
            case Operation.LINT | Operation.LINT_FIX:
                return parsers.parse_lint(output)
            case Operation.BUILD:
                return parsers.parse_build(output)
            case Operation.TEST:
                return parsers.parse_tests(output)
        return Unparseable(f"the JavaScript adapter does not read {operation.value} output")

    def progress_parser(self, operation: Operation) -> ProgressParser | None:
        return None

    def template(self, name: str) -> ProjectTemplate:
        return template(name)
