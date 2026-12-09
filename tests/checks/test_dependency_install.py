"""Gate 2: new dependencies are proven to exist, then installed by the installer of their
ecosystem, before the checks run."""

import asyncio
import os
import sys
from pathlib import Path
from typing import Any

from forja.checks.changes import Change, ChangeKind, Changes
from forja.checks.dependency_install import (
    DependencyInstallCheck,
    PlannedInstaller,
    Written,
    install_dependencies,
    locks_of,
    planned_installers,
    written_by,
)
from forja.checks.new_dependency import manifests_of
from forja.checks.registries import Response
from forja.core.adapters import CommandPlan, NotSupported
from forja.core.gates import Approved, Finding, GateInput
from forja.core.gates.models import Rejected
from forja.languages.go import GoAdapter
from forja.languages.python import PythonAdapter
from forja.languages.typescript import TypeScriptAdapter

MANIFEST = "requirements.txt"
ADAPTERS = [PythonAdapter(), GoAdapter(), TypeScriptAdapter()]
GO_MOD = "module m\n\ngo 1.22\n\nrequire example.com/lib v1.0.0\n"


async def get(url: str) -> Response | None:
    if "ghost" in url:
        return Response(404, b"")
    if "offline" in url:
        return None
    return Response(
        200, b'{"releases": {"1.0": [{"upload_time_iso_8601": "2020-01-01T00:00:00Z"}]}}'
    )


class Installer:
    def __init__(self, failure: str | None = None) -> None:
        self.calls: list[tuple[Path, str, frozenset[str]]] = []
        self.failure = failure

    async def __call__(self, worktree: Path, manifest: str, names: frozenset[str]) -> str | None:
        self.calls.append((worktree, manifest, names))
        return self.failure


def run(
    tmp_path: Path,
    texts: dict[str, str],
    before: dict[str, str] | None = None,
    *,
    installers: dict[str, Installer],
    only_dependencies: bool = True,
) -> tuple[list[str], tuple[str, ...]]:
    for name, text in texts.items():
        (tmp_path / name).write_text(text, encoding="utf-8")
    changes = Changes(tuple(Change(ChangeKind.MODIFIED, name) for name in texts), 0, ())
    done = asyncio.run(
        install_dependencies(
            tmp_path,
            changes,
            before or dict.fromkeys(texts, ""),
            manifests_of(ADAPTERS),
            installers,
            lambda change: only_dependencies,
            get,
        )
    )
    return [f"{f.target}: {f.message}" for f in done.findings], done.installed


def test_the_new_names_of_a_manifest_go_to_the_installer_of_its_ecosystem(tmp_path: Path) -> None:
    pip, go = Installer(), Installer()

    found = run(
        tmp_path,
        {MANIFEST: "flask\nrequests>=2.0\n", "go.mod": GO_MOD},
        {MANIFEST: "flask\n", "go.mod": "module m\n\ngo 1.22\n"},
        installers={"PyPI": pip, "Go": go},
    )

    assert found == ([], ("go.mod", MANIFEST))
    assert pip.calls == [(tmp_path, MANIFEST, frozenset({"requests"}))]
    assert go.calls == [(tmp_path, "go.mod", frozenset({"example.com/lib"}))]


def test_nothing_is_installed_when_no_name_is_new(tmp_path: Path) -> None:
    pip = Installer()

    same = {MANIFEST: "flask\n"}

    assert run(tmp_path, same, same, installers={"PyPI": pip}) == ([], ())
    assert pip.calls == []


def test_a_name_the_registry_does_not_list_is_never_installed(tmp_path: Path) -> None:
    pip = Installer()

    found, installed = run(tmp_path, {MANIFEST: "flask\nghost\n"}, installers={"PyPI": pip})

    assert found == [f"{MANIFEST}: ghost does not exist in the PyPI registry"]
    assert (pip.calls, installed) == ([], ())


def test_a_registry_that_does_not_answer_installs_nothing(tmp_path: Path) -> None:
    pip = Installer()

    found, _ = run(tmp_path, {MANIFEST: "offline\n"}, installers={"PyPI": pip})

    assert found == [f"{MANIFEST}: offline could not be checked in the PyPI registry"]
    assert pip.calls == []


def test_the_first_installer_that_fails_says_why_and_where_and_is_the_last_to_run(
    tmp_path: Path,
) -> None:
    go, pip = Installer("go failed (1): no such module"), Installer()

    found, installed = run(
        tmp_path, {MANIFEST: "a\nb\n", "go.mod": GO_MOD}, installers={"PyPI": pip, "Go": go}
    )

    assert found == ["go.mod: installing example.com/lib failed: go failed (1): no such module"]
    assert installed == ("go.mod",)
    assert pip.calls == []  # go.mod comes first


def test_a_manifest_of_an_ecosystem_with_no_installer_is_left_alone(tmp_path: Path) -> None:
    pip = Installer()

    found = run(
        tmp_path,
        {"package.json": '{"dependencies": {"ghost": "1"}}'},
        {"package.json": "{}"},
        installers={"PyPI": pip},
    )

    assert found == ([], ())
    assert pip.calls == []


def test_nothing_is_installed_for_a_manifest_whose_edit_is_not_of_dependencies_only(
    tmp_path: Path,
) -> None:
    pip = Installer()

    found = run(tmp_path, {MANIFEST: "flask\n"}, installers={"PyPI": pip}, only_dependencies=False)

    assert found == ([], ())  # the scope gate rejects the edit afterwards
    assert pip.calls == []


def test_the_check_rejects_with_its_findings_or_approves_when_it_has_none() -> None:
    data: Any = GateInput(Path("."), "head", "t", "s", "a")
    finding = Finding(message="x does not exist", target=MANIFEST)

    rejected = asyncio.run(DependencyInstallCheck((finding,)).evaluate(data))
    approved = asyncio.run(DependencyInstallCheck(()).evaluate(data))

    assert isinstance(rejected, Rejected) and rejected.findings == (finding,)
    assert isinstance(approved, Approved)
    assert DependencyInstallCheck(()).gate == 2


# -- what the installers wrote ---------------------------------------------------------------------


def changes_of(*files: Change) -> Changes:
    return Changes(files, 0, ())


def test_the_installers_wrote_only_the_lock_files_the_attempt_had_not_touched() -> None:
    before = changes_of(
        Change(ChangeKind.MODIFIED, "go.mod"),
        Change(ChangeKind.MODIFIED, "pkg/code.go"),
        Change(ChangeKind.RENAMED, "new.sum", "old.sum"),
    )
    after = changes_of(
        *before.files,
        Change(ChangeKind.MODIFIED, "go.sum"),
        Change(ChangeKind.ADDED, "sub/go.sum"),
        Change(ChangeKind.ADDED, "pkg/planted.go"),  # code of the package wrote it: not a lock
        Change(ChangeKind.MODIFIED, "sub/go.mod"),  # a manifest is the agent's, whoever wrote it
        Change(ChangeKind.DELETED, "gone.lock"),
        Change(ChangeKind.MODIFIED, "old.sum"),  # the attempt had renamed it
    )
    locks = {"go.sum", "sub/go.sum", "sub/go.mod", "gone.lock", "old.sum", "never-written.sum"}

    assert written_by(before, after, locks, manifests_of(ADAPTERS)) == ("go.sum", "sub/go.sum")
    assert written_by(before, after, set(), manifests_of(ADAPTERS)) == ()
    assert written_by(before, before, locks, manifests_of(ADAPTERS)) == ()


def test_the_lock_files_of_a_manifest_are_the_ones_the_adapters_say() -> None:
    class Locks(GoAdapter):
        def lock_files(self, manifest: str) -> tuple[str, ...]:
            return ("sub/go.sum",) if manifest == "sub/go.mod" else ()

    of = locks_of([PythonAdapter(), Locks()])

    assert of("sub/go.mod") == {"sub/go.sum"}
    assert of("go.mod") == frozenset()
    assert of(MANIFEST) == frozenset()  # pip writes no lock


def test_a_file_is_kept_as_written_only_while_it_is_as_the_installer_left_it(
    tmp_path: Path,
) -> None:
    worktree, written = tmp_path / "w", Written(tmp_path / "run" / "installed")
    (worktree / "sub").mkdir(parents=True)
    (worktree / "go.sum").write_text("one\n", encoding="utf-8")
    (worktree / "sub" / "go.sum").write_text("two\n", encoding="utf-8")
    assert written.kept("t1-a1", worktree) == ()  # nothing was written for it yet

    written.record("t1-a1", worktree, ("go.sum", "sub/go.sum", "never-made.lock"))

    assert written.kept("t1-a1", worktree) == ("go.sum", "sub/go.sum")
    assert written.kept("t1-a2", worktree) == ()  # another attempt, another worktree
    (worktree / "go.sum").write_text("one\nand what the agent added\n", encoding="utf-8")
    (worktree / "sub" / "go.sum").unlink()
    assert written.kept("t1-a1", worktree) == ()


def test_a_record_that_cannot_be_read_keeps_nothing(tmp_path: Path) -> None:
    written = Written(tmp_path)
    (tmp_path / "t1-a1.json").write_text("[1", encoding="utf-8")
    (tmp_path / "t1-a2.json").write_text("[]", encoding="utf-8")

    assert written.kept("t1-a1", tmp_path) == ()
    assert written.kept("t1-a2", tmp_path) == ()


# -- the installer whose tool is one command ------------------------------------------------------

# the host: what an interpreter needs to start, a proxy, a token, a variable of the ecosystem and
# one nobody asked for
HOST = {
    "PATH": os.environ.get("PATH", ""),
    "SYSTEMROOT": os.environ.get("SYSTEMROOT", ""),
    "HTTPS_PROXY": "proxy",
    "NPM_TOKEN": "secret",
    "GOFLAGS": "-mod=mod",
    "EDITOR": "vi",
}


def planned(tmp_path: Path, code: str, timeout: float = 60.0, **plan: Any) -> PlannedInstaller:
    """An installer whose command is this interpreter running ``code``, in the manifest's
    directory."""

    def of(worktree: Path, manifest: str) -> CommandPlan:
        return CommandPlan((sys.executable, "-c", code), (worktree / manifest).parent, **plan)

    return PlannedInstaller(of, HOST, timeout, tmp_path / "logs")


def test_the_command_the_adapter_planned_runs_where_it_says_with_the_environment_of_an_installation(
    tmp_path: Path,
) -> None:
    (tmp_path / "sub").mkdir()
    code = "import os, pathlib; pathlib.Path('ran').write_text(' '.join(sorted(os.environ)))"
    install = planned(tmp_path, code, env_allow=frozenset({"GOFLAGS"}), env_set={"SET": "1"})

    assert asyncio.run(install(tmp_path, "sub/go.mod", frozenset({"x"}))) is None

    seen = (tmp_path / "sub" / "ran").read_text(encoding="utf-8").split()
    # the proxy and what the plan asks for; no token, and nothing else of the host
    assert {"HTTPS_PROXY", "GOFLAGS", "SET", "PATH"} <= set(seen)
    assert not {"NPM_TOKEN", "EDITOR"} & set(seen)


def test_a_command_that_fails_is_reported_with_the_last_lines_it_wrote(tmp_path: Path) -> None:
    code = "import sys; [print('line', n) for n in range(9)]; sys.exit(3)"
    install = planned(tmp_path, code)

    failure = asyncio.run(install(tmp_path, "go.mod", frozenset({"x"})))

    program = Path(sys.executable).stem
    assert failure == f"{program} failed (3): line 4 | line 5 | line 6 | line 7 | line 8"
    assert (tmp_path / "logs" / f"{program}-1.log").is_file()


def test_a_command_that_overruns_its_time_is_stopped_and_reported(tmp_path: Path) -> None:
    install = planned(tmp_path, "import time; time.sleep(60)", timeout=0.5)

    failure = asyncio.run(install(tmp_path, "go.mod", frozenset({"x"})))

    assert failure is not None and "timed_out" in failure


def test_a_manifest_the_adapter_has_no_command_for_is_reported_with_the_reason(
    tmp_path: Path,
) -> None:
    def no_plan(worktree: Path, manifest: str) -> NotSupported:
        return NotSupported("install", "the project is installed by yarn")

    install = PlannedInstaller(no_plan, HOST, 60.0, tmp_path / "logs")

    assert asyncio.run(install(tmp_path, "package.json", frozenset({"x"}))) == (
        "the project is installed by yarn"
    )
    assert not (tmp_path / "logs").exists()


def test_the_ecosystems_whose_adapter_plans_the_command_get_an_installer(tmp_path: Path) -> None:
    class Plans(GoAdapter):
        def install_plan(self, worktree: Path, manifest: str) -> CommandPlan:
            return CommandPlan((sys.executable, "-c", "pass"), worktree)

    found = planned_installers([PythonAdapter(), Plans()], HOST, 60.0, tmp_path / "logs")

    async def install() -> str | None:
        return await found["Go"](tmp_path, "go.mod", frozenset({"x"}))

    assert list(found) == ["Go"]
    assert asyncio.run(install()) is None
