"""Gate 2: the dependencies an attempt adds are installed before anything runs.

The tests and the build of an attempt need the packages its manifests now declare. Before that, each
new name is proven to exist in the registry (a name the agent invented is never installed). Then
what each manifest gained is installed by the installer of its ecosystem, which is the tool of the
language: the adapter plans the command (``install_plan``, a capability outside its ``Protocol``,
as ``declared_dependencies`` is) and it runs here, with the environment of an installation and a
time limit. Python is the one that differs: pip installs into the environment of an interpreter,
so its installer is the environment of the run (``forja.languages.python.environment``), and the
environment of the repository is never touched.

Nothing is installed for a manifest whose edit touches more than its dependencies: the tools read
the whole manifest, and the scope gate rejects that edit afterwards. Anything that stops an
installation rejects the attempt with what stopped it. Age and use of the dependency are judged
later, by gate 10.

The tool also writes, in the worktree, the lock file the project has, and it goes into the commit
of the stage. The agent may not edit a lock file, so the lock files the installers wrote are kept
apart (``Written``): they are not read as a change of the attempt when the same worktree is
judged again. Which files are the lock of a manifest is said by the adapter (``lock_files``);
anything else an installation leaves in the worktree is judged as the attempt's.
"""

import hashlib
import itertools
import json
from collections.abc import Awaitable, Callable, Collection, Iterable, Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from forja.checks.base import decided, rejected
from forja.checks.changes import Change, Changes
from forja.checks.new_dependency import (
    Declared,
    Manifests,
    added_dependencies,
    is_manifest,
    unproven_dependencies,
)
from forja.checks.registries import HttpGet, urllib_get
from forja.core.adapters import CommandPlan, NotSupported, read_output_lines
from forja.core.atomic import atomic_write_bytes
from forja.core.gates import Approved, Finding, GateInput, GateResult
from forja.core.isolation.environment import INSTALL_ENVIRONMENT, filter_environment
from forja.core.process import Outcome, ProcessIdentity, ProcessRunner, ProcessSpec

# installs what one manifest gained: the worktree, the manifest (relative to it) and the new
# names; the error text when it could not, else None
Installer = Callable[[Path, str, frozenset[str]], Awaitable[str | None]]
Installers = Mapping[str, Installer]  # by ecosystem, as ``Declared.ecosystem`` names it
# (worktree, manifest) -> the command of the tool that fetches what the manifest now declares
InstallPlan = Callable[[Path, str], CommandPlan | NotSupported]
# manifest -> the lock files the tool of its ecosystem writes for it, relative to the worktree
Locks = Callable[[str], frozenset[str]]

TAIL = 5  # lines of the installer's output that go into the error


class _Quiet:
    """The output of an installer is read from its log, and only when it fails."""

    def intent(self, operation_id: str, details: Mapping[str, object]) -> None:
        pass

    def started(self, operation_id: str, identity: ProcessIdentity) -> None:
        pass

    def progress(self, operation_id: str, channel: str, line: str) -> None:
        pass

    def effect(self, operation_id: str, details: Mapping[str, object]) -> None:
        pass


class PlannedInstaller:
    """The installer of an ecosystem whose tool is one command. The adapter plans it and it runs
    here, in the worktree, with what an installation may see of the host (proxy and certificates,
    no key or token), the variables the plan asks for and a time limit."""

    def __init__(
        self, plan: InstallPlan, env: Mapping[str, str], timeout: float, logs: Path
    ) -> None:
        self._plan = plan
        self._env = env
        self._timeout = timeout
        self._logs = logs
        self._numbers = itertools.count(1)

    async def __call__(self, worktree: Path, manifest: str, names: frozenset[str]) -> str | None:
        plan = self._plan(worktree, manifest)
        if isinstance(plan, NotSupported):
            return plan.reason or f"no installer for {manifest}"
        environment = filter_environment(
            self._env,
            adapter_allow=plan.env_allow,
            base_allow=INSTALL_ENVIRONMENT,
            extra=plan.env_set,
        )
        program = Path(plan.argv[0]).stem
        number = next(self._numbers)
        log = self._logs / f"{program}-{number}.log"
        spec = ProcessSpec(plan.argv, plan.cwd, environment.values, self._timeout)
        self._logs.mkdir(parents=True, exist_ok=True)
        result = await ProcessRunner(_Quiet()).run(f"install-{program}-{number}", spec, log)
        if result.outcome is Outcome.EXITED and result.exit_code == 0:
            return None
        what = result.outcome.value if result.outcome is not Outcome.EXITED else "failed"
        tail = " | ".join(read_output_lines(log)[-TAIL:])
        return f"{program} {what} ({result.exit_code}): {tail}"


def planned_installers(
    adapters: Iterable[Any], env: Mapping[str, str], timeout: float, logs: Path
) -> dict[str, Installer]:
    """The installers of the ecosystems whose adapter plans the command of its tool."""
    found: dict[str, Installer] = {}
    for adapter in adapters:
        plan = getattr(adapter, "install_plan", None)
        if callable(plan):
            found[adapter.dependency_ecosystem] = PlannedInstaller(plan, env, timeout, logs)
    return found


def with_installer(manifests: Manifests, installers: Installers) -> Manifests:
    """The manifests of the ecosystems that have an installer; the others are left alone."""

    def declared(path: str, text: str) -> Declared | None:
        found = manifests(path, text)
        return found if found is not None and found.ecosystem in installers else None

    return declared


def locks_of(adapters: Iterable[Any]) -> Locks:
    """The lock files of a manifest, said by the adapters that know them (``lock_files``, a
    capability outside the ``Protocol``): the files, relative to the worktree, that the tool of
    the ecosystem writes when it installs what the manifest declares. A manifest no adapter
    answers for has none."""
    known = tuple(adapters)

    def of(manifest: str) -> frozenset[str]:
        found: set[str] = set()
        for adapter in known:
            read = getattr(adapter, "lock_files", None)
            if callable(read):
                found.update(read(manifest))
        return frozenset(found)

    return of


@dataclass(frozen=True)
class Installation:
    findings: tuple[Finding, ...] = ()  # what stops the attempt
    installed: tuple[str, ...] = ()  # the manifests an installer ran for, whatever came of it


async def install_dependencies(
    worktree: Path,
    changes: Changes,
    before: dict[str, str],
    manifests: Manifests,
    installers: Installers,
    dependency_edit: Callable[[Change], bool],
    get: HttpGet = urllib_get,
) -> Installation:
    """Install what the changed manifests gained. What stops the attempt is a new name the
    registry does not list or cannot be asked about, or an installer that failed; the first
    installer that fails is the last one to run. A manifest whose edit ``dependency_edit`` does
    not take for one of dependencies only has nothing installed, and no finding here."""
    own = with_installer(manifests, installers)
    unproven = await unproven_dependencies(worktree, changes, before, own, get)
    if unproven:
        return Installation(tuple(unproven))
    added, _ = added_dependencies(worktree, changes, before, own)
    edits = {change.path: change for change in changes.files}
    installed: list[str] = []
    for (path, declared), names in sorted(added.items(), key=lambda item: item[0][0]):
        if not dependency_edit(edits[path]):
            continue
        installed.append(path)
        failure = await installers[declared.ecosystem](worktree, path, names)
        if failure:
            message = f"installing {', '.join(sorted(names))} failed: {failure}"
            return Installation((Finding(message=message, target=path),), tuple(installed))
    return Installation(installed=tuple(installed))


def written_by(
    before: Changes, after: Changes, locks: Collection[str], manifests: Manifests
) -> tuple[str, ...]:
    """The lock files the installers left changed in the worktree, given its changes ``before``
    and ``after`` they ran: the ones of ``locks`` the attempt had not touched. Nothing else an
    installation leaves there is taken for the installer's: installing runs code of the package,
    and a file that code wrote is judged as a change of the attempt. A manifest is never one of
    them either: it is the agent's to edit, and its edit is judged whoever wrote to it last."""
    touched = {path for change in before.files for path in (change.path, change.old_path) if path}
    return tuple(
        change.path
        for change in after.files
        if change.exists_now
        and change.path in locks
        and change.path not in touched
        and not is_manifest(manifests, change.path)
    )


def _digest(path: Path) -> str | None:
    try:
        return hashlib.sha256(path.read_bytes()).hexdigest()
    except OSError:
        return None


class Written:
    """What the installers wrote in the worktree of each attempt, with the content it had. It is
    kept outside the worktree, where the agent does not write."""

    def __init__(self, directory: Path) -> None:
        self._directory = directory

    def _file(self, attempt: str) -> Path:
        return self._directory / f"{attempt}.json"

    def kept(self, attempt: str, worktree: Path) -> tuple[str, ...]:
        """The files written for ``attempt`` that are still as the installer left them. One that
        changed since is a change of the attempt, like any other."""
        try:
            known = json.loads(self._file(attempt).read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return ()
        if not isinstance(known, dict):
            return ()
        return tuple(
            path for path, digest in sorted(known.items()) if _digest(worktree / path) == digest
        )

    def record(self, attempt: str, worktree: Path, paths: Iterable[str]) -> None:
        """Keep ``paths`` as written for ``attempt``, with the content they have now."""
        found = {path: digest for path in paths if (digest := _digest(worktree / path))}
        if found:
            data = json.dumps(found, indent=1, sort_keys=True).encode("utf-8")
            atomic_write_bytes(self._file(attempt), data)


@dataclass(frozen=True)
class DependencyInstallCheck:
    """The verdict of ``install_dependencies``, which ran before the checks so that the checks
    run in the environment it made."""

    findings: tuple[Finding, ...]
    id: str = "dependency_install"
    gate: int = 2
    requires: frozenset[str] = frozenset()

    async def evaluate(self, data: GateInput) -> GateResult:
        async def judge() -> GateResult:
            return rejected(list(self.findings)) if self.findings else Approved()

        return await decided(judge())
