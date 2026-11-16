import asyncio
import shutil

import pytest

from forja.toolchain.install import InstallError, install_tool
from forja.toolchain.load import load_manifest
from tests.core.idempotency.conftest import repo  # noqa: F401 - re-exported as a fixture


@pytest.fixture(scope="session")
def stryker(tmp_path_factory: pytest.TempPathFactory) -> str:
    """The StrykerJS of the manifest, installed as ``forja instalar`` installs it, once for the
    run. Needs npm and the network."""
    npm = shutil.which("npm")
    if npm is None:
        pytest.skip("npm is not installed")
    root = tmp_path_factory.mktemp("tools")
    try:
        done = asyncio.run(install_tool(load_manifest(), "stryker-js", root, npm=(npm,)))
    except InstallError as error:
        pytest.skip(f"StrykerJS could not be installed: {error}")
    return str(done.executable)
