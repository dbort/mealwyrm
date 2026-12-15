from pathlib import Path

import pytest


@pytest.fixture(autouse=True)
def user_config(
    tmp_path_factory: pytest.TempPathFactory, monkeypatch: pytest.MonkeyPatch
) -> Path:
    """Isolate every test from the real home directory; return its config directory."""
    home = tmp_path_factory.mktemp("home")
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("XDG_CONFIG_HOME", str(home / "xdg"))
    monkeypatch.delenv("MEALWYRM_HOME", raising=False)
    return home / "xdg"
