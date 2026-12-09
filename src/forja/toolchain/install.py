"""Installs one tool of the manifest into the Forja's own folder.

Nothing leaves the folder: no administrator, no change to the user's PATH. The artifact is
downloaded, its size and checksum are compared with the manifest, and only then it is unpacked.
A tool is either installed whole, marked by ``MARKER`` written last, or not installed at all: a
failure removes what it made. Installing again what is installed does nothing.
"""

import asyncio
import base64
import hashlib
import json
import os
import shutil
import sys
import tarfile
import urllib.request
import uuid
import zipfile
from collections.abc import Callable, Mapping
from contextlib import suppress
from dataclasses import dataclass
from importlib import resources
from importlib.resources.abc import Traversable
from pathlib import Path, PurePosixPath
from urllib.parse import urlsplit

from forja.core.isolation.environment import install_environment
from forja.core.paths import forja_home
from forja.core.process import Outcome, ProcessIdentity, ProcessRunner, ProcessSpec
from forja.toolchain.load import (
    NoArtifactForPlatform,
    UnknownTool,
    artifact_for,
    current_platform,
    find_tool,
)
from forja.toolchain.manifest import Artifact, Manifest, Platform, Tool

MARKER = ".forja-installed"
DOWNLOAD_TIMEOUT = 60.0  # seconds without an answer from the origin
PIP_TIMEOUT = 900.0
NPM_TIMEOUT = 900.0
_CHUNK = 1 << 20
_TAIL = 5  # lines of the installer's output that go into the error

Fetch = Callable[[str, Path, int], None]
"""Saves the file at an https URL to a path; raises ``OSError`` when it cannot, or when the file
is longer than the given number of bytes (the size the manifest names)."""


class InstallError(Exception):
    """The tool was not installed; says which tool, from where, and what went wrong."""

    def __init__(self, tool: str, url: str, reason: str) -> None:
        self.tool = tool
        self.url = url
        self.reason = reason
        super().__init__(f"{tool}: {reason} ({url})")


@dataclass(frozen=True)
class Installed:
    tool: str
    version: str
    directory: Path
    executable: Path
    already: bool  # it was installed before this call, and nothing ran


def tools_dir(**kwargs: object) -> Path:
    """Where the Forja keeps the tools it installs, inside its home."""
    return forja_home(**kwargs) / "tools"  # type: ignore[arg-type]


def https_fetch(url: str, destination: Path, limit: int) -> None:
    with urllib.request.urlopen(url, timeout=DOWNLOAD_TIMEOUT) as response:  # noqa: S310
        announced = response.headers.get("Content-Length")
        if announced is not None and announced.isdigit() and int(announced) > limit:
            raise OSError(f"the origin announces {announced} bytes, more than the {limit} expected")
        total = 0
        with destination.open("wb") as out:
            while chunk := response.read(_CHUNK):
                total += len(chunk)
                if total > limit:
                    raise OSError(f"the origin sent more than the {limit} bytes expected")
                out.write(chunk)


class _Collector:
    """Sink that keeps the output lines of the installer and drops everything else."""

    def __init__(self) -> None:
        self.lines: list[str] = []

    def intent(self, operation_id: str, details: Mapping[str, object]) -> None:
        pass

    def started(self, operation_id: str, identity: ProcessIdentity) -> None:
        pass

    def progress(self, operation_id: str, channel: str, line: str) -> None:
        self.lines.append(line)

    def effect(self, operation_id: str, details: Mapping[str, object]) -> None:
        pass


def _digest(path: Path, algorithm: str) -> str:
    hasher = hashlib.new(algorithm)
    with path.open("rb") as handle:
        while chunk := handle.read(_CHUNK):
            hasher.update(chunk)
    return hasher.hexdigest()


def _verify(file: Path, artifact: Artifact) -> str | None:
    """The reason the downloaded file is not the one the manifest names, else ``None``."""
    size = file.stat().st_size
    if size != artifact.size:
        return f"the file has {size} bytes, the manifest says {artifact.size}"
    found = _digest(file, artifact.algorithm)
    if found != artifact.checksum:
        return (
            f"the {artifact.algorithm} checksum is {found}, the manifest says {artifact.checksum}"
        )
    return None


class _Escapes(OSError):
    """An archive entry would land outside the folder it is unpacked into."""


def _unzip(file: Path, destination: Path) -> None:
    root = destination.resolve()
    with zipfile.ZipFile(file) as archive:
        for member in archive.infolist():
            target = (destination / member.filename).resolve()
            if target != root and root not in target.parents:
                raise _Escapes(f"the archive writes outside its folder: {member.filename}")
        archive.extractall(destination)


def _untar(file: Path, destination: Path) -> None:
    with tarfile.open(file) as archive:
        archive.extractall(destination, filter="data")  # refuses paths and links that escape


def _unpack(file: Path, artifact: Artifact, destination: Path) -> None:
    if artifact.kind in ("zip", "nupkg"):
        _unzip(file, destination)
    elif artifact.kind in ("tar.gz", "tar.xz"):
        _untar(file, destination)
    elif artifact.kind == "binary":
        shutil.copyfile(file, destination / artifact.executable_path)


async def _install_wheel(tool: Tool, url: str, wheel: Path, destination: Path, python: str) -> None:
    """A virtual environment of its own, with the wheel in it. The environment is made where it
    stays, because the scripts it holds name its own path."""
    # Limit: pip resolves the dependencies of the wheel with no
    # checksum from the manifest.
    steps = (
        (python, "-m", "venv", str(destination)),
        (
            str(_venv_python(destination)),
            *("-m", "pip", "install", "--disable-pip-version-check", "--no-input", str(wheel)),
        ),
    )
    for command in steps:
        collector = _Collector()
        # pip runs the code of the packages it installs: it gets no key and no token
        spec = ProcessSpec(
            command, destination.parent, install_environment(os.environ), PIP_TIMEOUT
        )
        log = destination.parent / f".{tool.name}-install.log"
        result = await ProcessRunner(collector).run(f"install-{tool.name}", spec, log)
        with suppress(OSError):
            log.unlink()
        if result.outcome is not Outcome.EXITED or result.exit_code != 0:
            tail = last_lines(collector.lines)
            raise InstallError(tool.name, url, f"{' '.join(command[:4])} failed: {tail}")


def _locks() -> Traversable:
    """Where the lock files of the npm tools are, inside the package: a folder for each tool."""
    return resources.files("forja.toolchain").joinpath("npm")


def _locked(tool: Tool, artifact: Artifact) -> tuple[bytes, bytes]:
    """The ``package.json`` and the ``package-lock.json`` shipped for an npm tool, once the lock
    is seen to name the artifact of the manifest with the checksum the manifest gives it. The
    lock is what says which packages are installed, so it must be the lock of this version."""
    folder = _locks().joinpath(tool.name)
    try:
        package = folder.joinpath("package.json").read_bytes()
        lock = folder.joinpath("package-lock.json").read_bytes()
        packages = json.loads(lock)["packages"].values()
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as error:
        reason = f"its lock file cannot be read: {error}"
        raise InstallError(tool.name, artifact.url, reason) from error
    digest = base64.b64encode(bytes.fromhex(artifact.checksum)).decode("ascii")
    wanted = {"resolved": artifact.url, "integrity": f"{artifact.algorithm}-{digest}"}
    if not any(wanted.items() <= entry.items() for entry in packages if isinstance(entry, dict)):
        raise InstallError(
            tool.name, artifact.url, "its lock file does not name the artifact of the manifest"
        )
    return package, lock


def _npm(manifest: Manifest, root: Path, target: Platform) -> tuple[str, ...] | None:
    """The npm that installs an npm tool: the one of the Node the Forja installed, which comes
    with it, or else the one on the PATH."""
    with suppress(UnknownTool, NoArtifactForPlatform):
        node = find_installed(manifest, "node", root, target=target)
        if node is not None:
            beside = node.executable.parent / ("npm.cmd" if sys.platform == "win32" else "npm")
            if beside.is_file():
                return (str(beside),)
    found = shutil.which("npm")
    return None if found is None else (found,)


async def _install_npm(
    tool: Tool, artifact: Artifact, destination: Path, npm: tuple[str, ...] | None
) -> None:
    """The packages the lock file names, in a folder of their own. npm compares each one with the
    checksum the lock gives it (``npm ci`` installs nothing else), and runs no script of any of
    them."""
    package, lock = _locked(tool, artifact)
    if npm is None:
        raise InstallError(tool.name, artifact.url, "npm was not found: install node first")
    destination.mkdir()
    # beside the two, whatever else the Forja ships for the tool: settings that load the
    # packages have to sit in the folder the packages are in
    for name, data in _shipped(tool).items():
        (destination / name).write_bytes(data)
    (destination / "package.json").write_bytes(package)
    (destination / "package-lock.json").write_bytes(lock)
    command = (*npm, "ci", "--ignore-scripts", "--no-audit", "--no-fund", "--loglevel=error")
    collector = _Collector()
    # npm gets no key and no token, as pip gets none
    spec = ProcessSpec(command, destination, install_environment(os.environ), NPM_TIMEOUT)
    log = destination.parent / f".{tool.name}-install.log"
    result = await ProcessRunner(collector).run(f"install-{tool.name}", spec, log)
    with suppress(OSError):
        log.unlink()
    if result.outcome is not Outcome.EXITED or result.exit_code != 0:
        raise InstallError(tool.name, artifact.url, f"npm ci failed: {last_lines(collector.lines)}")


def _shipped(tool: Tool) -> dict[str, bytes]:
    """Every file the Forja ships for an npm tool, by name: the two that say which packages are
    installed and, where the tool has them, its own settings. None when there is no such folder."""
    try:
        files = sorted(_locks().joinpath(tool.name).iterdir(), key=lambda entry: entry.name)
        return {entry.name: entry.read_bytes() for entry in files if entry.is_file()}
    except OSError:
        return {}


def _jar_list(tool: Tool) -> Traversable:
    """The list of the jars that go beside the jar of a tool, inside the package."""
    return resources.files("forja.toolchain").joinpath("jars", tool.name, "jars.json")


def _companions(tool: Tool, artifact: Artifact) -> tuple[Artifact, ...]:
    """The jars a tool needs beside its own, as the list shipped with the Forja names them: each
    one the exact file of a Maven repository, with its size and its checksum."""
    try:
        entries = json.loads(_jar_list(tool).read_bytes())["jars"]
        return tuple(
            Artifact(
                kind="jar",
                executable_path=PurePosixPath(urlsplit(entry["url"]).path).name,
                **entry,
            )
            for entry in entries
        )
    except (OSError, ValueError, KeyError, TypeError) as error:  # a list that does not hold too
        reason = f"its list of jars cannot be read: {error}"
        raise InstallError(tool.name, artifact.url, reason) from error


def _install_jars(
    tool: Tool, artifact: Artifact, download: Path, destination: Path, fetch: Fetch
) -> None:
    """The jar of the tool and, beside it, the jars its list names. Each one is downloaded apart
    from the folder of the tool and compared with the list before it goes in."""
    companions = _companions(tool, artifact)
    destination.mkdir()
    shutil.copyfile(download, destination / artifact.executable_path)
    for jar in companions:
        staged = download.parent / jar.executable_path
        try:
            fetch(jar.url, staged, jar.size)
        except OSError as error:
            raise InstallError(tool.name, jar.url, f"the download failed: {error}") from error
        if (reason := _verify(staged, jar)) is not None:
            raise InstallError(tool.name, jar.url, reason)
        shutil.copyfile(staged, destination / jar.executable_path)


def _mark(tool: Tool, artifact: Artifact) -> dict[str, str]:
    """What the marker of a complete install says. An npm tool is also what the Forja ships for
    it: when a new version of the Forja changes the lock or the settings and keeps the version of
    the tool, what is installed is no longer the tool, and it is installed again. The same goes
    for a tool of jars and the list of the jars beside it."""
    mark = {"version": tool.version, "checksum": artifact.checksum}
    if artifact.kind == "npm":
        hasher = hashlib.sha256()
        for name, data in _shipped(tool).items():
            hasher.update(name.encode("utf-8") + b"\0" + data + b"\0")
        mark["shipped"] = hasher.hexdigest()
    elif artifact.kind == "jar":
        with suppress(OSError):
            mark["shipped"] = hashlib.sha256(_jar_list(tool).read_bytes()).hexdigest()
    return mark


def last_lines(lines: list[str]) -> str:
    return " | ".join(lines[-_TAIL:])


def _venv_python(directory: Path) -> Path:
    if sys.platform == "win32":
        return directory / "Scripts" / "python.exe"
    return directory / "bin" / "python"


def _installed(directory: Path, tool: Tool, artifact: Artifact) -> Path | None:
    """The executable, when ``directory`` holds this exact version of the tool, complete."""
    try:
        marker = json.loads((directory / MARKER).read_text("utf-8"))
    except (OSError, ValueError):
        return None
    executable = directory / artifact.executable_path
    same = marker == _mark(tool, artifact)
    return executable if same and executable.is_file() else None


def find_installed(
    manifest: Manifest, name: str, root: Path, *, target: Platform | None = None
) -> Installed | None:
    """Where tool ``name`` is, when its pinned version is installed whole under ``root``."""
    tool = find_tool(manifest, name)
    artifact = artifact_for(manifest, name, current_platform() if target is None else target)
    directory = root / name / tool.version
    executable = _installed(directory, tool, artifact)
    if executable is None:
        return None
    return Installed(name, tool.version, directory, executable, already=True)


async def install_tool(
    manifest: Manifest,
    name: str,
    root: Path,
    *,
    target: Platform | None = None,
    fetch: Fetch = https_fetch,
    python: str = sys.executable,
    npm: tuple[str, ...] | None = None,
    on_stage: Callable[[str], None] = lambda _stage: None,
) -> Installed:
    """Install tool ``name`` under ``root`` (``<root>/<name>/<version>``) and return where it is.
    ``on_stage`` hears each stage as it begins: downloading, checksum, extracting, verifying."""
    tool = find_tool(manifest, name)
    target = current_platform() if target is None else target
    artifact = artifact_for(manifest, name, target)
    directory = root / name / tool.version
    if (executable := _installed(directory, tool, artifact)) is not None:
        return Installed(name, tool.version, directory, executable, already=True)

    staging = root / name / f".download-{uuid.uuid4().hex[:8]}"
    download = staging / PurePosixPath(urlsplit(artifact.url).path).name  # pip needs the wheel name
    try:
        _clear(directory)
        staging.mkdir(parents=True)
        on_stage("downloading")
        try:
            await asyncio.to_thread(fetch, artifact.url, download, artifact.size)
        except OSError as error:
            raise InstallError(name, artifact.url, f"the download failed: {error}") from error
        on_stage("checksum")
        if (reason := _verify(download, artifact)) is not None:
            raise InstallError(name, artifact.url, reason)
        on_stage("extracting")
        if artifact.kind == "wheel":
            await _install_wheel(tool, artifact.url, download, directory, python)
        elif artifact.kind == "npm":
            await _install_npm(tool, artifact, directory, npm or _npm(manifest, root, target))
        elif artifact.kind == "jar":
            await asyncio.to_thread(_install_jars, tool, artifact, download, directory, fetch)
        else:
            directory.mkdir()
            try:
                _unpack(download, artifact, directory)
            except (OSError, zipfile.BadZipFile, tarfile.TarError) as error:
                raise InstallError(name, artifact.url, f"cannot unpack it: {error}") from error
        on_stage("verifying")
        executable = directory / artifact.executable_path
        if not executable.is_file():
            raise InstallError(name, artifact.url, f"{artifact.executable_path} is not in it")
        if sys.platform != "win32":
            executable.chmod(executable.stat().st_mode | 0o111)
        (directory / MARKER).write_text(json.dumps(_mark(tool, artifact)), encoding="utf-8")
    except BaseException:
        _clear(directory)
        raise
    finally:
        shutil.rmtree(staging, ignore_errors=True)
    return Installed(name, tool.version, directory, executable, already=False)


def _clear(directory: Path) -> None:
    if directory.exists():
        shutil.rmtree(directory, ignore_errors=True)
