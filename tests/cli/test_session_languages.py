from pathlib import Path

import pytest

from forja.cli import session
from forja.cli.session import languages, repo_python
from forja.core.adapters import LanguageCapability


def interpreter_of(registry: object) -> tuple[str, ...]:
    project = registry.project("python")  # type: ignore[attr-defined]
    return project._adapter._python  # type: ignore[no-any-return]


def test_a_python_project_uses_the_interpreter_the_run_gives_it_when_it_is_made(
    tmp_path: Path,
) -> None:
    current = [("one",)]
    registry = languages(tmp_path, lambda: current[0])

    assert interpreter_of(registry) == ("one",)
    current[0] = ("two",)
    assert interpreter_of(registry) == ("two",)


def test_without_an_interpreter_from_the_run_a_python_project_uses_the_repositorys(
    tmp_path: Path,
) -> None:
    registry = languages(tmp_path)

    assert interpreter_of(registry) == repo_python(tmp_path)


@pytest.mark.parametrize("found", [Path("C:/tools/cosmic-ray/Scripts/python.exe"), None])
def test_a_python_project_runs_its_mutants_only_with_the_cosmic_ray_the_forja_installed(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, found: Path | None
) -> None:
    monkeypatch.setattr(session, "find_cosmic_ray", lambda: found)

    registry = languages(tmp_path, lambda: ("one",))

    for adapter in (registry.project("python")._adapter, registry.language("python")):
        offered = LanguageCapability.MUTATION in adapter.capabilities
        assert offered is (found is not None)
        assert adapter._cosmic_ray == found  # type: ignore[attr-defined]


@pytest.mark.parametrize("found", [Path("C:/tools/stryker-net/Stryker.CLI.dll"), None])
def test_a_csharp_project_runs_its_mutants_only_with_the_stryker_net_the_forja_installed(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, found: Path | None
) -> None:
    monkeypatch.setattr(session, "find_stryker_net", lambda: found)

    registry = languages(tmp_path)

    for adapter in (registry.project("csharp")._adapter, registry.language("csharp")):
        offered = LanguageCapability.MUTATION in adapter.capabilities
        assert offered is (found is not None)
