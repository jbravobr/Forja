"""The installer on a tool made of npm packages: the lock file the Forja ships decides what is
installed, and it has to pin the very tarball the manifest names. No network, and no npm: the
one the tests find leaves the script where the real one would."""

import base64
import hashlib
import json
import os
import sys
from pathlib import Path
from typing import Any

import pytest

from forja.core.process import ProcessSpec
from forja.toolchain import install as install_module
from forja.toolchain.install import LOCK_NAME, MARKER, InstallError, _locked, _npm, packages_of
from forja.toolchain.load import artifact_for, load_manifest, parse_manifest
from forja.toolchain.manifest import Manifest, Platform
from tests.toolchain.test_install import (
    HERE,
    WINDOWS,
    Origin,
    listing,
    manifest_for,
    run,
    zip_bytes,
)

SCRIPT = "node_modules/tool/bin/tool.js"
CONTENT = b"the tarball of the package"
WHAT_NPM_CI_LEAVES = (
    "import pathlib; p = pathlib.Path('node_modules/tool/bin'); "
    "p.mkdir(parents=True); (p / 'tool.js').write_text('//')"
)
NODE = """
schema_version = 1

[[tools]]
name = "node"
executable = "node"
purpose = "Node."
license = "MIT"
version = "1.0.0"
needed_by = "always"

[tools.artifacts.{here}]
url = "https://example.org/node.zip"
kind = "zip"
size = {size}
algorithm = "sha256"
checksum = "{checksum}"
checksum_source = "https://example.org/checksums.txt"
executable_path = "node/node.exe"
"""


def pinned(content: bytes) -> str:
    """The integrity the registry gives a tarball, as a lock file writes it."""
    return "sha512-" + base64.b64encode(hashlib.sha512(content).digest()).decode("ascii")


def launcher(tmp_path: Path) -> Path:
    return tmp_path / "node" / ("npm.cmd" if WINDOWS else "npm")


@pytest.fixture
def source(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """The folder the Forja ships for the tool: what it depends on, the lock and its settings."""
    folder = tmp_path / "shipped" / "tool"
    folder.mkdir(parents=True)
    lock = {"packages": {"node_modules/tool": {"version": "1.2.3", "integrity": pinned(CONTENT)}}}
    (folder / "package.json").write_text("{}", encoding="utf-8")
    (folder / LOCK_NAME).write_text(json.dumps(lock), encoding="utf-8")
    (folder / "settings.mjs").write_text("export default [];", encoding="utf-8")
    monkeypatch.setattr(install_module, "packages_of", lambda tool: folder)
    return folder


@pytest.fixture
def npm(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> list[ProcessSpec]:
    """An npm that is found, and whose run leaves the tool's script where ``npm ci`` would. What
    it was started with is kept."""
    seen: list[ProcessSpec] = []

    def recorded(command: tuple[str, ...], *args: Any, **kwargs: Any) -> ProcessSpec:
        seen.append(ProcessSpec(command, *args, **kwargs))
        return ProcessSpec((sys.executable, "-c", WHAT_NPM_CI_LEAVES), *args, **kwargs)

    monkeypatch.setattr(install_module, "_npm", lambda manifest, root, target: launcher(tmp_path))
    monkeypatch.setattr(install_module, "ProcessSpec", recorded)
    return seen


def manifest() -> Manifest:
    return manifest_for(CONTENT, "npm", SCRIPT, algorithm="sha512")


def test_the_packages_are_installed_from_the_lock_the_forja_ships_and_no_script_of_theirs_runs(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, source: Path, npm: list[ProcessSpec]
) -> None:
    monkeypatch.setenv("GITHUB_TOKEN", "secret")
    root = tmp_path / "tools"

    done = run(manifest(), "tool", root, target=HERE, fetch=Origin(CONTENT))

    assert done.executable == root / "tool" / "1.2.3" / SCRIPT
    assert (done.directory / MARKER).is_file()
    for name in ("package.json", LOCK_NAME, "settings.mjs"):
        assert (done.directory / name).is_file()
    (spec,) = npm
    found = launcher(tmp_path)
    assert spec.command == (str(found), "ci", "--ignore-scripts", "--no-audit", "--no-fund")
    assert spec.cwd == done.directory
    assert "GITHUB_TOKEN" not in spec.env
    path = next(value for name, value in spec.env.items() if name.upper() == "PATH")
    assert path.split(os.pathsep)[0] == str(found.parent)  # the Node beside this npm


def test_installing_again_what_is_installed_starts_no_npm(
    tmp_path: Path, source: Path, npm: list[ProcessSpec]
) -> None:
    root = tmp_path / "tools"
    run(manifest(), "tool", root, target=HERE, fetch=Origin(CONTENT))

    again = run(manifest(), "tool", root, target=HERE, fetch=Origin(CONTENT))

    assert again.already
    assert len(npm) == 1


def test_a_change_in_what_the_forja_ships_for_the_tool_installs_it_again(
    tmp_path: Path, source: Path, npm: list[ProcessSpec]
) -> None:
    root = tmp_path / "tools"
    run(manifest(), "tool", root, target=HERE, fetch=Origin(CONTENT))
    (source / "settings.mjs").write_text("export default [{}];", encoding="utf-8")

    assert install_module.find_installed(manifest(), "tool", root, target=HERE) is None

    again = run(manifest(), "tool", root, target=HERE, fetch=Origin(CONTENT))

    assert not again.already
    assert len(npm) == 2
    assert (again.directory / "settings.mjs").read_text("utf-8") == "export default [{}];"
    assert install_module.find_installed(manifest(), "tool", root, target=HERE) is not None


def test_a_file_that_moves_in_what_the_forja_ships_is_a_change_too(
    tmp_path: Path, source: Path, npm: list[ProcessSpec]
) -> None:
    root = tmp_path / "tools"
    run(manifest(), "tool", root, target=HERE, fetch=Origin(CONTENT))
    (source / "settings.mjs").rename(source / "rules.mjs")

    assert install_module.find_installed(manifest(), "tool", root, target=HERE) is None


@pytest.mark.parametrize(
    "lock",
    [
        json.dumps({"packages": {"node_modules/tool": {"integrity": pinned(b"another tarball")}}}),
        json.dumps({"packages": {"node_modules/tool": {"integrity": "sha1-eA=="}}}),
        json.dumps({"packages": {"node_modules/other": {"integrity": pinned(CONTENT)}}}),
        json.dumps({"packages": {"node_modules/tool": {"integrity": "sha512-not base64!"}}}),
        "{}",
        "not json",
    ],
    ids=["another tarball", "not sha512", "another package", "not base64", "empty", "not json"],
)
def test_a_lock_that_does_not_pin_the_tarball_of_the_manifest_installs_nothing(
    tmp_path: Path, source: Path, npm: list[ProcessSpec], lock: str
) -> None:
    (source / LOCK_NAME).write_text(lock, encoding="utf-8")
    root = tmp_path / "tools"

    with pytest.raises(InstallError, match="does not pin the package the manifest names"):
        run(manifest(), "tool", root, target=HERE, fetch=Origin(CONTENT))

    assert npm == []
    assert listing(root) == ["tool"]


def test_a_tool_shipped_without_a_lock_installs_nothing(
    tmp_path: Path, source: Path, npm: list[ProcessSpec]
) -> None:
    (source / LOCK_NAME).unlink()

    with pytest.raises(InstallError, match="does not pin"):
        run(manifest(), "tool", tmp_path / "tools", target=HERE, fetch=Origin(CONTENT))


def test_without_npm_the_packages_are_not_installed(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, source: Path
) -> None:
    monkeypatch.setattr(install_module, "_npm", lambda manifest, root, target: None)
    root = tmp_path / "tools"

    with pytest.raises(InstallError, match="npm is not installed"):
        run(manifest(), "tool", root, target=HERE, fetch=Origin(CONTENT))

    assert listing(root) == ["tool"]


def test_an_npm_that_fails_installs_nothing_and_says_what_npm_said(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, source: Path
) -> None:
    failing = (sys.executable, "-c", "import sys; print('npm error E404'); sys.exit(1)")
    monkeypatch.setattr(install_module, "_npm", lambda manifest, root, target: launcher(tmp_path))
    monkeypatch.setattr(
        install_module,
        "ProcessSpec",
        lambda command, *args, **kwargs: ProcessSpec(failing, *args, **kwargs),
    )
    root = tmp_path / "tools"

    with pytest.raises(InstallError, match="npm ci failed: npm error E404"):
        run(manifest(), "tool", root, target=HERE, fetch=Origin(CONTENT))

    assert listing(root) == ["tool"]


def test_an_npm_that_leaves_no_script_installs_nothing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, source: Path
) -> None:
    nothing = (sys.executable, "-c", "pass")
    monkeypatch.setattr(install_module, "_npm", lambda manifest, root, target: launcher(tmp_path))
    monkeypatch.setattr(
        install_module,
        "ProcessSpec",
        lambda command, *args, **kwargs: ProcessSpec(nothing, *args, **kwargs),
    )
    root = tmp_path / "tools"

    with pytest.raises(InstallError, match="is not in it"):
        run(manifest(), "tool", root, target=HERE, fetch=Origin(CONTENT))

    assert listing(root) == ["tool"]


def test_npm_is_the_one_beside_the_node_the_forja_installed_when_the_path_has_none(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    content = zip_bytes({"node/node.exe": b"x", "node/npm.cmd": b"x", "node/npm": b"x"})
    checksum = hashlib.sha256(content).hexdigest()
    with_node = parse_manifest(NODE.format(here=HERE, size=len(content), checksum=checksum))
    root = tmp_path / "tools"
    monkeypatch.setenv("PATH", str(tmp_path / "empty"))

    assert _npm(with_node, root, HERE) is None  # no Node installed yet

    run(with_node, "node", root, target=HERE, fetch=Origin(content))
    for name in ("npm", "npm.cmd"):
        (root / "node" / "1.0.0" / "node" / name).chmod(0o755)
    found = _npm(with_node, root, HERE)

    assert found is not None
    assert found.parent == root / "node" / "1.0.0" / "node"
    assert _npm(manifest_for(b"x", "binary", "tool"), root, HERE) is None  # no Node to install


def test_npm_on_the_path_is_used_before_any_other(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    folder = tmp_path / "bin"
    folder.mkdir()
    for name in ("npm", "npm.cmd"):
        (folder / name).write_text("x", encoding="utf-8")
        (folder / name).chmod(0o755)
    monkeypatch.setenv("PATH", str(folder))

    found = _npm(manifest_for(b"x", "binary", "tool"), tmp_path / "tools", HERE)

    assert found is not None
    assert found.parent == folder


@pytest.mark.parametrize("name", ["prettier", "eslint"])
def test_the_lock_the_forja_ships_pins_the_very_tarball_the_manifest_names(name: str) -> None:
    shipped = load_manifest()
    lock = json.loads((packages_of(name) / LOCK_NAME).read_text("utf-8"))
    packages = {path: entry for path, entry in lock["packages"].items() if path}

    targets: tuple[Platform, ...] = ("windows-x64", "linux-x64")
    for target in targets:
        artifact = artifact_for(shipped, name, target)
        assert artifact.kind == "npm"
        assert packages[f"node_modules/{name}"]["resolved"] == artifact.url
        assert _locked(packages_of(name), name) == artifact.checksum
    assert all(entry["integrity"].startswith("sha512-") for entry in packages.values())
    assert not any(entry.get("hasInstallScript") for entry in packages.values())


def test_the_rules_of_the_forjas_eslint_are_shipped_beside_its_lock() -> None:
    assert (packages_of("eslint") / "eslint.config.mjs").is_file()
