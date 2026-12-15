import json
import re
import subprocess
import tomllib
from pathlib import Path

import pytest

from install_cookcli import COOK
from mealwyrm import init as init_module
from mealwyrm.cli import main
from mealwyrm.instance import default_file, find_instance, read_default, write_default

RECIPE = """---
servings: 2
---

Fry @carrots{2} in @olive oil{1%tbsp}.
"""


def snapshot(root: Path) -> dict[str, object]:
    """Map everything under `root` to its content, link target, or None for a folder."""
    return {
        str(path.relative_to(root)): path.readlink()
        if path.is_symlink()
        else None
        if path.is_dir()
        else path.read_bytes()
        for path in root.rglob("*")
    }


def make_recipes(folder: Path) -> Path:
    folder.mkdir(parents=True)
    (folder / "soup.cook").write_text(RECIPE)
    return folder


def make_store(folder: Path) -> Path:
    folder.mkdir(parents=True)
    (folder / "packages.toml").write_text("")
    (folder / "aisle.conf").write_text("[my section]\ncarrots\n")
    return folder


def settings(instance: Path) -> dict[str, object]:
    return tomllib.loads((instance / "config" / "mealwyrm.toml").read_text())


def fails_unchanged(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], *args: str
) -> str:
    """Run an init that must fail and change nothing; return its error message."""

    def state() -> tuple[object, object]:
        file = default_file()
        return snapshot(tmp_path), file.read_bytes() if file.exists() else None

    before = state()
    assert main(["init", *args]) == 1
    assert state() == before
    output = capsys.readouterr()
    assert output.out == ""
    return output.err


@pytest.mark.parametrize("existing", [True, False])
def test_creates_instance(
    existing: bool, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    instance = tmp_path / "parent" / "home"
    if existing:
        instance.mkdir(parents=True)
    assert main(["init", str(instance)]) == 0
    assert set(snapshot(instance)) == {
        "config",
        "config/aisle.conf",
        "config/mealwyrm.toml",
        "config/pantry.conf",
        "feedback",
        "menus",
        "staging",
        "store",
        "store/aisle.conf",
        "store/packages.toml",
    }
    output = capsys.readouterr().out
    assert str(instance) in output
    assert "Add your recipe folders under [recipe_roots]" in output
    assert find_instance() == instance


def test_current_directory(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    instance = tmp_path / "home-meals"
    instance.mkdir()
    monkeypatch.chdir(instance)
    assert main(["init", "."]) == 0
    assert Path("config/mealwyrm.toml").is_file()
    assert read_default() == instance


def test_own_store_survives_a_move(tmp_path: Path) -> None:
    main(["init", str(tmp_path / "old")])
    moved = (tmp_path / "old").rename(tmp_path / "new")
    aisle = moved / "config" / "aisle.conf"
    assert aisle.is_symlink()
    assert aisle.resolve() == moved / "store" / "aisle.conf"


def test_given_store(tmp_path: Path) -> None:
    store = make_store(Path.home() / 'the "corner" shop')
    before = snapshot(store)
    instance = tmp_path / "meals"
    assert main(["init", str(instance), "--store", '~/the "corner" shop']) == 0
    assert settings(instance) == {"store": str(store)}
    assert not (instance / "store").exists()
    assert (instance / "config" / "aisle.conf").resolve() == store / "aisle.conf"
    assert snapshot(store) == before


@pytest.mark.parametrize("name", ["packages.toml", "aisle.conf"])
@pytest.mark.parametrize("unreadable", [True, False])
def test_incomplete_store(
    name: str, unreadable: bool, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    store = make_store(tmp_path / "shop")
    (store / name).unlink()
    if unreadable:
        (store / name).mkdir()
    error = fails_unchanged(
        tmp_path, capsys, str(tmp_path / "meals"), "--store", str(store)
    )
    assert str(store / name) in error


def test_instance_inside_the_store(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    store = make_store(tmp_path / "shop")
    error = fails_unchanged(
        tmp_path, capsys, str(store / "meals"), "--store", str(store)
    )
    assert "must not be inside the store folder" in error


def test_recipe_roots(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    family = make_recipes(Path.home() / "recipes")
    friends = make_recipes(tmp_path / 'the "friends"')
    before = snapshot(family), snapshot(friends)
    instance = tmp_path / "meals"
    args = ["--recipes", "family=~/recipes", "--recipes", f"a-b_2={friends}"]
    assert main(["init", str(instance), *args]) == 0
    assert settings(instance) == {
        "import_root": "family",
        "recipe_roots": {"family": str(family), "a-b_2": str(friends)},
    }
    links = {path.name: path.readlink() for path in (instance / "recipes").iterdir()}
    assert links == {"family": family, "a-b_2": friends}
    assert (snapshot(family), snapshot(friends)) == before
    assert "Imports will go to recipe root 'family'" in capsys.readouterr().out


def test_relative_option_paths_become_absolute(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    store = make_store(tmp_path / "shop")
    recipes = make_recipes(tmp_path / "recipes")
    monkeypatch.chdir(tmp_path)
    args = ["--store", "shop", "--recipes", "family=recipes"]
    assert main(["init", "meals", *args]) == 0
    instance = tmp_path / "meals"
    assert settings(instance) == {
        "store": str(store),
        "import_root": "family",
        "recipe_roots": {"family": str(recipes)},
    }
    assert (instance / "config" / "aisle.conf").readlink() == store / "aisle.conf"
    assert (instance / "recipes" / "family").readlink() == recipes


@pytest.mark.parametrize(
    ("options", "message"),
    [
        (["{tmp}/recipes"], "needs <name>=<folder>"),
        (["my recipes={tmp}/recipes"], "invalid recipe root name 'my recipes'"),
        (["={tmp}/recipes"], "invalid recipe root name ''"),
        (["é={tmp}/recipes"], "invalid recipe root name 'é'"),
        (["a={tmp}/recipes", "a={tmp}/other"], "'a' is given more than once"),
        (["a="], "'a' has no folder"),
        (["a={tmp}/missing"], "'a' is not a readable folder"),
        (["a={tmp}/recipes/soup.cook"], "'a' is not a readable folder"),
        (["a={tmp}/unlistable"], "'a' is not a readable folder"),
        (["a={tmp}/unsearchable"], "'a' is not a readable folder"),
        (["a={tmp}/recipes", "b={tmp}/link"], "'a' .* and 'b' .* overlap"),
        (["a={tmp}/recipes/sub", "b={tmp}/recipes"], "'a' .* and 'b' .* overlap"),
        (["a={tmp}"], "must not contain each other"),
        (["a={tmp}/meals/recipes"], "must not contain each other"),
    ],
)
def test_recipe_root_mistakes(
    options: list[str],
    message: str,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    recipes = make_recipes(tmp_path / "recipes")
    (recipes / "sub").mkdir()
    make_recipes(tmp_path / "other")
    make_recipes(tmp_path / "meals" / "recipes")
    (tmp_path / "link").symlink_to(recipes)
    # Executable, so that only the check for a folder rejects it.
    (recipes / "soup.cook").chmod(0o700)
    (tmp_path / "unlistable").mkdir(mode=0o300)
    (tmp_path / "unsearchable").mkdir(mode=0o600)
    args = [f"--recipes={option.format(tmp=tmp_path)}" for option in options]
    error = fails_unchanged(tmp_path, capsys, str(tmp_path / "meals"), *args)
    assert re.search(message, error)


@pytest.mark.parametrize("content", ["file", ".hidden"])
def test_directory_with_content(
    content: str, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    (tmp_path / "meals").mkdir()
    (tmp_path / "meals" / content).touch()
    error = fails_unchanged(tmp_path, capsys, str(tmp_path / "meals"))
    assert f"{tmp_path / 'meals'} is not empty" in error


def test_directory_is_a_file(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    (tmp_path / "meals").touch()
    error = fails_unchanged(tmp_path, capsys, str(tmp_path / "meals"))
    assert f"{tmp_path / 'meals'} is not a directory" in error


def test_unreadable_directory(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    (tmp_path / "meals").mkdir(mode=0o300)
    error = fails_unchanged(tmp_path, capsys, str(tmp_path / "meals"))
    assert f"cannot read {tmp_path / 'meals'}" in error


def test_path_that_is_not_utf8(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    error = fails_unchanged(tmp_path, capsys, str(tmp_path / "caf\udce9"))
    assert "path is not valid UTF-8" in error


def test_empty_directory_name(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    (tmp_path / "current").mkdir()
    monkeypatch.chdir(tmp_path / "current")
    assert "a path is empty" in fails_unchanged(tmp_path, capsys, "")


@pytest.mark.parametrize("existing", [True, False])
@pytest.mark.parametrize("failing", ["_settings", "write_default"])
def test_failure_midway_is_undone(
    existing: bool,
    failing: str,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    recipes = make_recipes(tmp_path / "recipes")
    write_default(tmp_path / "deleted")
    instance = tmp_path / "parent" / "meals"
    if existing:
        instance.mkdir(parents=True)

    def fail(*_: object) -> None:
        raise OSError("disk full")

    args = [str(instance), "--recipes", f"family={recipes}"]
    with monkeypatch.context() as patch:
        patch.setattr(init_module, failing, fail)
        assert "disk full" in fails_unchanged(tmp_path, capsys, *args)
    assert main(["init", *args]) == 0


def test_interrupt_is_undone(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    def interrupt(*_: object) -> None:
        raise KeyboardInterrupt

    monkeypatch.setattr(init_module, "write_default", interrupt)
    with pytest.raises(KeyboardInterrupt):
        main(["init", str(tmp_path / "parent" / "meals")])
    assert snapshot(tmp_path) == {}


def test_failure_to_make_the_directory_is_undone(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    instance = tmp_path / "parent" / "meals"
    mkdir = Path.mkdir

    def fail_at_instance(path: Path) -> None:
        if path == instance:
            raise PermissionError("Permission denied")
        mkdir(path)

    monkeypatch.setattr(Path, "mkdir", fail_at_instance)
    assert "Permission denied" in fails_unchanged(tmp_path, capsys, str(instance))


def test_later_init_keeps_the_default(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    main(["init", str(tmp_path / "first")])
    capsys.readouterr()
    assert main(["init", str(tmp_path / "second")]) == 0
    assert read_default() == tmp_path / "first"
    output = capsys.readouterr().out
    assert f"still {tmp_path / 'first'}, recorded in {default_file()}" in output
    assert "Set $MEALWYRM_HOME to select another instance" in output


def test_inaccessible_default_is_kept(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    locked = tmp_path / "locked"
    (locked / "first").mkdir(parents=True)
    write_default(locked / "first")
    locked.chmod(0)
    try:
        assert main(["init", str(tmp_path / "second")]) == 0
    finally:
        locked.chmod(0o700)
    assert read_default() == locked / "first"
    assert f"still {locked / 'first'}" in capsys.readouterr().out


@pytest.mark.parametrize("existing", [True, False])
def test_recreating_the_default(
    existing: bool, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    instance = tmp_path / "meals"
    write_default(instance)
    if existing:
        instance.mkdir()
    assert main(["init", str(instance)]) == 0
    assert read_default() == instance
    output = capsys.readouterr().out
    assert f"It is the default instance, recorded in {default_file()}" in output


@pytest.mark.parametrize("deleted", ["deleted", "file/deleted"])
def test_deleted_default_is_replaced(
    deleted: str, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    (tmp_path / "file").touch()
    write_default(tmp_path / deleted)
    assert main(["init", str(tmp_path / "meals")]) == 0
    assert read_default() == tmp_path / "meals"
    output = capsys.readouterr().out
    assert f"{tmp_path / deleted}, no longer exists" in output


def test_malformed_default(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    default_file().parent.mkdir(parents=True)
    default_file().write_text("instance = ")
    error = fails_unchanged(tmp_path, capsys, str(tmp_path / "meals"))
    assert str(default_file()) in error


@pytest.mark.parametrize("same", [True, False])
def test_warns_when_environment_selects_another(
    same: bool,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    selected = tmp_path / ("meals" if same else "other")
    monkeypatch.setenv("MEALWYRM_HOME", str(selected))
    assert main(["init", str(tmp_path / "meals")]) == 0
    warning = f"later commands will use {selected} instead"
    assert (warning in capsys.readouterr().out) is not same


def test_relative_environment_naming_the_new_instance(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("MEALWYRM_HOME", "meals")
    assert main(["init", "meals"]) == 0
    assert "later commands will use" not in capsys.readouterr().out


@pytest.mark.parametrize("with_store", [True, False])
@pytest.mark.parametrize("with_recipes", [True, False])
def test_settings_parse_when_uncommented(
    with_store: bool, with_recipes: bool, tmp_path: Path
) -> None:
    args = []
    if with_store:
        args += ["--store", str(make_store(tmp_path / "shop"))]
    if with_recipes:
        args += ["--recipes", f"mine={make_recipes(tmp_path / 'recipes')}"]
    main(["init", str(tmp_path / "meals"), *args])
    set_by_options = {"store"} if with_store else set()
    if with_recipes:
        set_by_options |= {"import_root", "recipe_roots"}
    assert settings(tmp_path / "meals").keys() == set_by_options

    text = (tmp_path / "meals" / "config" / "mealwyrm.toml").read_text()
    uncommented = tomllib.loads(re.sub(r"^#(?=[^\s#])", "", text, flags=re.MULTILINE))
    tables = {key for key, value in uncommented.items() if isinstance(value, dict)}
    assert tables == {"recipe_roots", "diet"}
    assert {"store", "import_root", "people"} <= uncommented.keys()
    assert len(uncommented["recipe_roots"]) == (1 if with_recipes else 2)


def test_package_example_parses_when_uncommented(tmp_path: Path) -> None:
    main(["init", str(tmp_path / "meals")])
    text = (tmp_path / "meals" / "store" / "packages.toml").read_text()
    assert tomllib.loads(text) == {}
    uncommented = re.sub(r"^#(?=[^\s#])", "", text, flags=re.MULTILINE)
    assert tomllib.loads(uncommented).keys() == {"carrots"}


@pytest.mark.parametrize("with_store", [True, False])
def test_cook_reads_the_instance(with_store: bool, tmp_path: Path) -> None:
    if not COOK.exists():
        pytest.fail("the pinned CookCLI is not installed; run tools/install_cookcli.py")
    recipes = make_recipes(tmp_path / "recipes")
    instance = tmp_path / "meals"
    args = ["--recipes", f"family={recipes}"]
    if with_store:
        args += ["--store", str(make_store(tmp_path / "shop"))]
    assert main(["init", str(instance), *args]) == 0
    (instance / "menus" / "week.menu").write_text(
        "== Monday ==\n- @./recipes/family/soup{}\n"
    )
    result = subprocess.run(
        [COOK, "shopping-list", "menus/week.menu", "-f", "json"],
        cwd=instance,
        capture_output=True,
        text=True,
        check=True,
    )
    assert result.stderr == ""
    items = {
        section["category"]: [item["name"] for item in section["items"]]
        for section in json.loads(result.stdout)
    }
    assert items == {"my section" if with_store else "produce": ["carrots"]}
