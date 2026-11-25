"""The installation of new dependencies inside the real pipeline, over a real git repository:
the lock file the installer writes in the worktree is not a change of the attempt, also when
the same worktree is judged again, and anything else in the worktree is."""

import asyncio
import json
from pathlib import Path

import pytest

from forja.checks.registries import Response
from forja.core.gates.models import Approved, Rejected
from forja.languages.python import PythonAdapter
from tests.checks.support import SAMPLE, Scene, judge_with
from tests.core.idempotency.conftest import Repo, repo  # noqa: F401 - re-exported as a fixture

MANIFEST = "pyproject.toml"
LOCK = "sample.lock"
PLANTED = "src/sample/planted.py"
WITH_FLASK = SAMPLE[MANIFEST].replace(
    'version = "0"\n', 'version = "0"\ndependencies = ["flask"]\n'
)
SCOPE = ("src/sample/mod.py", MANIFEST)


async def listed(url: str) -> Response | None:
    return Response(
        200, b'{"releases": {"1.0": [{"upload_time_iso_8601": "2020-01-01T00:00:00Z"}]}}'
    )


class Locking:
    """An installer that writes a lock file beside the manifest when there is none, as the tool
    of a language does; and, with ``plants``, another file, as code of a package could."""

    def __init__(self, plants: bool = False) -> None:
        self.calls: list[tuple[str, frozenset[str]]] = []
        self.plants = plants

    async def __call__(self, worktree: Path, manifest: str, names: frozenset[str]) -> str | None:
        self.calls.append((manifest, names))
        lock = (worktree / manifest).with_name(LOCK)
        if not lock.exists():
            lock.write_text(f"locked: {', '.join(sorted(names))}\n", encoding="utf-8")
        if self.plants:
            (worktree / PLANTED).write_text("PLANTED = 1\n", encoding="utf-8")
        return None


@pytest.fixture
def lock_of_the_manifest(monkeypatch: pytest.MonkeyPatch) -> None:
    """The adapter of the sample project says which file is the lock of its manifest."""

    def lock_files(self: PythonAdapter, manifest: str) -> tuple[str, ...]:
        return (LOCK,) if manifest == MANIFEST else ()

    monkeypatch.setattr(PythonAdapter, "lock_files", lock_files, raising=False)


def scene_with(repo: Repo, tmp_path: Path, installer: Locking) -> Scene:  # noqa: F811
    return Scene(
        repo,
        tmp_path / "scene",
        gate_10={"installers": {"PyPI": installer}, "registry_get": listed},
    )


def scope_of(scene: Scene) -> object:
    outcome = asyncio.run(scene.measurer.judge(scene.context(scope=SCOPE), scene.recorder.sinks))
    return next(run.result for run in outcome.runs if run.check_id == "scope")


def targets(result: object) -> list[str | None]:
    assert isinstance(result, Rejected)
    return [finding.target for finding in result.findings]


@pytest.mark.usefixtures("lock_of_the_manifest")
def test_the_lock_the_installer_wrote_is_not_a_change_of_the_attempt_when_it_is_judged_again(
    repo: Repo,  # noqa: F811
    tmp_path: Path,
) -> None:
    installer = Locking()
    scene = scene_with(repo, tmp_path, installer)
    scene.write(MANIFEST, WITH_FLASK)

    first = scope_of(scene)

    assert first == Approved()
    assert installer.calls == [(MANIFEST, frozenset({"flask"}))]
    assert (repo.path / LOCK).read_text(encoding="utf-8") == "locked: flask\n"
    record = scene.work / "run" / "installed" / "t1-a1.json"
    assert list(json.loads(record.read_text(encoding="utf-8"))) == [LOCK]

    again = scope_of(scene)  # the run was cut and resumed: the lock is in the worktree already

    assert again == Approved()
    assert len(installer.calls) == 2
    # the lock goes into the commit of the stage with the manifest
    assert LOCK in repo.sh("status", "--porcelain")


@pytest.mark.usefixtures("lock_of_the_manifest")
def test_a_lock_the_agent_changed_after_the_installer_wrote_it_is_a_change_of_the_attempt(
    repo: Repo,  # noqa: F811
    tmp_path: Path,
) -> None:
    scene = scene_with(repo, tmp_path, Locking())
    scene.write(MANIFEST, WITH_FLASK)
    assert scope_of(scene) == Approved()
    scene.write(LOCK, "locked: flask\nand what the agent added\n")

    assert targets(scope_of(scene)) == [LOCK]


@pytest.mark.usefixtures("lock_of_the_manifest")
def test_a_lock_the_agent_wrote_is_a_change_of_the_attempt_and_is_never_taken_for_the_installers(
    repo: Repo,  # noqa: F811
    tmp_path: Path,
) -> None:
    scene = scene_with(repo, tmp_path, Locking())
    scene.write(MANIFEST, WITH_FLASK)
    scene.write(LOCK, "locked: what the agent wanted\n")

    assert targets(scope_of(scene)) == [LOCK]
    assert targets(scope_of(scene)) == [LOCK]


@pytest.mark.usefixtures("lock_of_the_manifest")
def test_what_an_installation_leaves_in_the_worktree_besides_the_lock_is_judged_with_the_attempt(
    repo: Repo,  # noqa: F811
    tmp_path: Path,
) -> None:
    scene = scene_with(repo, tmp_path, Locking(plants=True))
    scene.write(MANIFEST, WITH_FLASK)

    # in the judgment that installed, and in every one after it
    assert targets(scope_of(scene)) == [PLANTED]
    assert targets(scope_of(scene)) == [PLANTED]


def test_a_file_no_adapter_calls_a_lock_is_a_change_of_the_attempt_whoever_wrote_it(
    repo: Repo,  # noqa: F811
    tmp_path: Path,
) -> None:
    scene = scene_with(repo, tmp_path, Locking())
    scene.write(MANIFEST, WITH_FLASK)

    assert targets(scope_of(scene)) == [LOCK]
    assert not (scene.work / "run" / "installed").exists()


def test_an_attempt_with_no_new_dependency_runs_no_installer_and_keeps_no_record(
    repo: Repo,  # noqa: F811
    tmp_path: Path,
) -> None:
    installer = Locking()
    scene = scene_with(repo, tmp_path, installer)
    scene.write("src/sample/mod.py", "def add(a: int, b: int) -> int:\n    return b + a\n")

    assert judge_with(scene, "scope") == Approved()
    assert installer.calls == []
    assert not (scene.work / "run" / "installed").exists()
