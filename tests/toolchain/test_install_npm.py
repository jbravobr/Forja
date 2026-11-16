"""What an npm tool is besides its packages: the files the Forja ships for it. Settings that load
the packages are installed beside them, and a change in any shipped file installs the tool again.
The installer of the packages themselves is in ``test_install``; no network here, and no npm."""

from pathlib import Path

from forja.toolchain import install as install_module
from forja.toolchain.install import MARKER, Installed
from forja.toolchain.load import load_manifest
from tests.toolchain import test_install as base
from tests.toolchain.test_install import (
    HERE,
    Origin,
    lock_for,
    manifest_for,
    npm_manifest,
    run,
    ship,
    zip_bytes,
)

npm = base.npm  # a fake npm, and the folder the shipped files are read from

CONTENT = b"the package of the tool"
SETTINGS = "settings.mjs"


def shipped(tmp_path: Path, settings: str = "export default [];") -> Path:
    ship(tmp_path, lock_for(CONTENT))
    folder = tmp_path / "locks" / "tool"
    (folder / SETTINGS).write_text(settings, encoding="utf-8")
    return folder


def install(tmp_path: Path, npm: tuple[str, ...]) -> Installed:
    manifest = npm_manifest(CONTENT)
    return run(manifest, "tool", tmp_path / "tools", target=HERE, fetch=Origin(CONTENT), npm=npm)


def installed(tmp_path: Path) -> bool:
    manifest = npm_manifest(CONTENT)
    return (
        install_module.find_installed(manifest, "tool", tmp_path / "tools", target=HERE) is not None
    )


def test_the_settings_shipped_for_the_tool_are_installed_beside_its_packages(
    tmp_path: Path, npm: tuple[str, ...]
) -> None:
    shipped(tmp_path)

    done = install(tmp_path, npm)

    assert (done.directory / SETTINGS).read_text(encoding="utf-8") == "export default [];"
    assert (done.directory / "package-lock.json").is_file()
    assert (done.directory / MARKER).is_file()


def test_a_change_in_what_the_forja_ships_for_the_tool_installs_it_again(
    tmp_path: Path, npm: tuple[str, ...]
) -> None:
    folder = shipped(tmp_path)
    install(tmp_path, npm)
    assert installed(tmp_path)

    (folder / SETTINGS).write_text("export default [{}];", encoding="utf-8")

    assert not installed(tmp_path)
    again = install(tmp_path, npm)
    assert not again.already
    assert (again.directory / SETTINGS).read_text(encoding="utf-8") == "export default [{}];"
    assert installed(tmp_path)
    assert install(tmp_path, npm).already


def test_a_shipped_file_that_changes_its_name_is_a_change_too(
    tmp_path: Path, npm: tuple[str, ...]
) -> None:
    folder = shipped(tmp_path)
    install(tmp_path, npm)

    (folder / SETTINGS).rename(folder / "rules.mjs")

    assert not installed(tmp_path)


def test_a_tool_that_is_no_npm_package_is_marked_by_its_version_and_checksum_alone(
    tmp_path: Path,
) -> None:
    content = zip_bytes({"bin/tool": b"x"})
    manifest = manifest_for(content)

    done = run(manifest, "tool", tmp_path, target=HERE, fetch=Origin(content))

    marker = (done.directory / MARKER).read_text(encoding="utf-8")
    assert "shipped" not in marker


def test_the_rules_of_the_forjas_eslint_are_shipped_beside_its_lock() -> None:
    tool = next(tool for tool in load_manifest().tools if tool.name == "eslint")

    assert set(install_module._shipped(tool)) == {
        "eslint.config.mjs",
        "package-lock.json",
        "package.json",
    }
