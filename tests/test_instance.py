from pathlib import Path

import pytest

from mealwyrm.errors import MealwyrmError
from mealwyrm.instance import default_file, find_instance, read_default, write_default


def make_instance(directory: Path) -> Path:
    (directory / "config").mkdir(parents=True)
    (directory / "config" / "mealwyrm.toml").touch()
    return directory


@pytest.mark.parametrize("value", [None, ""])
def test_default_file_without_xdg_config_home(
    value: str | None, monkeypatch: pytest.MonkeyPatch
) -> None:
    if value is None:
        monkeypatch.delenv("XDG_CONFIG_HOME")
    else:
        monkeypatch.setenv("XDG_CONFIG_HOME", value)
    assert default_file().parent == Path.home() / ".config" / "mealwyrm"


def test_default_file_in_xdg_config_home(user_config: Path) -> None:
    assert default_file().parent == user_config / "mealwyrm"


def test_default_round_trips_unusual_characters() -> None:
    path = Path('/srv/a "b" \\c\n\x7f é')
    write_default(path)
    assert read_default() == path


def test_failed_write_keeps_the_old_default(monkeypatch: pytest.MonkeyPatch) -> None:
    write_default(Path("/srv/old"))

    def fail(*_: object) -> None:
        raise OSError("disk full")

    with monkeypatch.context() as patch:
        patch.setattr(Path, "replace", fail)
        with pytest.raises(OSError, match="disk full"):
            write_default(Path("/srv/new"))
    assert read_default() == Path("/srv/old")
    assert list(default_file().parent.iterdir()) == [default_file()]


def test_precedence(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    explicit, home, default = (
        make_instance(tmp_path / name) for name in ("explicit", "env", "default")
    )
    write_default(default)
    assert find_instance() == default
    monkeypatch.setenv("MEALWYRM_HOME", "")
    assert find_instance() == default
    monkeypatch.setenv("MEALWYRM_HOME", str(home))
    assert find_instance() == home
    assert find_instance(explicit) == explicit


def test_relative_choice_becomes_absolute(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    instance = make_instance(tmp_path / "meals")
    monkeypatch.chdir(tmp_path)
    assert find_instance(Path("meals")) == instance
    monkeypatch.setenv("MEALWYRM_HOME", "meals")
    assert find_instance() == instance


def test_unreadable_default_file() -> None:
    default_file().mkdir(parents=True)
    with pytest.raises(MealwyrmError, match="cannot read the default instance"):
        find_instance()


def test_nothing_selected() -> None:
    with pytest.raises(MealwyrmError, match="run `mealwyrm init <dir>`"):
        find_instance()


@pytest.mark.parametrize("source", ["explicit", "environment", "default"])
def test_unusable_choice_never_falls_back(
    source: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    chosen = tmp_path / "chosen"
    write_default(make_instance(tmp_path / "default"))
    explicit = None
    if source == "explicit":
        explicit = chosen
    elif source == "environment":
        monkeypatch.setenv("MEALWYRM_HOME", str(chosen))
    else:
        write_default(chosen)
    with pytest.raises(MealwyrmError, match=r"chosen .* does not exist"):
        find_instance(explicit)
    chosen.mkdir()
    with pytest.raises(MealwyrmError, match=r"chosen .* is not an instance"):
        find_instance(explicit)


@pytest.mark.parametrize(
    "content",
    [b"instance = ", b"", b"instance = 3", b'instance = "relative"', b"\xff"],
)
def test_malformed_default_file(content: bytes) -> None:
    default_file().parent.mkdir(parents=True)
    default_file().write_bytes(content)
    with pytest.raises(MealwyrmError, match="cannot read the default instance") as info:
        find_instance()
    assert str(default_file()) in str(info.value)
