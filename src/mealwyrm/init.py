"""Creation of an instance: the `mealwyrm init` command."""

import os
import shutil
from collections.abc import Mapping, Sequence
from importlib import resources
from pathlib import Path
from string import Template

from mealwyrm.errors import MealwyrmError
from mealwyrm.instance import (
    HOME_VARIABLE,
    SETTINGS_FILE,
    default_file,
    home_from_environment,
    read_default,
    write_default,
)
from mealwyrm.paths import absolute_path
from mealwyrm.roots import check_root_folders, check_root_name
from mealwyrm.tomltext import toml_string

STORE_FILES = ("packages.toml", "aisle.conf")


def init_instance(
    directory: str, store: str | None = None, recipes: Sequence[str] = ()
) -> list[str]:
    """Create an instance in `directory` and return messages that describe the result.

    `store` is an existing store folder; without it the instance gets its own. `recipes`
    holds `<name>=<folder>` recipe roots, and imports go to the first.

    Raises MealwyrmError, with `directory` and the recorded default unchanged.
    """
    instance = absolute_path(directory)
    roots = _parse_roots(recipes)
    check_root_folders(roots, instance)
    store_folder = None
    if store is not None:
        store_folder = absolute_path(store, expand_user=True)
        _check_store(store_folder)
        if instance.is_relative_to(store_folder):
            raise MealwyrmError(
                f"the instance ({instance}) must not be inside the store folder "
                f"({store_folder})"
            )
    old_default = read_default()
    home = home_from_environment()
    _check_vacant(instance)

    is_default = (
        old_default is None or old_default == instance or _is_deleted(old_default)
    )
    _create(instance, store_folder, roots, record_default=is_default)

    messages = [f"Created instance {instance}"]
    if roots:
        name, folder = next(iter(roots.items()))
        messages.append(f"Imports will go to recipe root {name!r} ({folder}).")
    else:
        messages.append(
            "It has no recipe roots yet. Add your recipe folders under [recipe_roots] in "
            f"{instance / SETTINGS_FILE}."
        )
    if not is_default:
        messages.append(
            f"The default instance is still {old_default}, recorded in {default_file()}. "
            f"Set ${HOME_VARIABLE} to select another instance."
        )
    elif old_default in (None, instance):
        messages.append(f"It is the default instance, recorded in {default_file()}.")
    else:
        messages.append(
            f"The previous default, {old_default}, no longer exists, so this is now the "
            f"default instance, recorded in {default_file()}."
        )
    if home is not None and home != instance:
        messages.append(
            f"${HOME_VARIABLE} is set, so later commands will use {home} instead of the "
            "new instance."
        )
    return messages


def _parse_roots(options: Sequence[str]) -> dict[str, Path]:
    roots: dict[str, Path] = {}
    for option in options:
        name, equals, folder = option.partition("=")
        if not equals:
            raise MealwyrmError(f"--recipes needs <name>=<folder>, not {option!r}")
        check_root_name(name)
        if name in roots:
            raise MealwyrmError(f"recipe root name {name!r} is given more than once")
        if not folder:
            raise MealwyrmError(f"recipe root {name!r} has no folder")
        roots[name] = absolute_path(folder, expand_user=True)
    return roots


def _check_store(folder: Path) -> None:
    for name in STORE_FILES:
        try:
            with (folder / name).open("rb") as file:
                file.read(1)
        except OSError as error:
            raise MealwyrmError(
                f"cannot read store file {folder / name}: {error.strerror}"
            ) from error


def _is_deleted(path: Path) -> bool:
    try:
        path.stat()
    except (FileNotFoundError, NotADirectoryError):
        return True
    except OSError:
        # It may still exist, so it must not lose its place as the default.
        return False
    return False


def _check_vacant(directory: Path) -> None:
    try:
        if any(directory.iterdir()):
            raise MealwyrmError(f"{directory} is not empty")
    except FileNotFoundError:
        pass
    except NotADirectoryError:
        raise MealwyrmError(f"{directory} is not a directory") from None
    except OSError as error:
        raise MealwyrmError(f"cannot read {directory}: {error.strerror}") from error


def _create(
    instance: Path,
    store: Path | None,
    roots: Mapping[str, Path],
    *,
    record_default: bool,
) -> None:
    missing = [
        path for path in (instance, *instance.parents) if not os.path.exists(path)
    ]
    made: list[Path] = []
    try:
        try:
            for path in reversed(missing):
                path.mkdir()
                made.append(path)
            # Filled in place: replacing an existing directory would strand a shell whose
            # current directory it is, and fails on a mount point.
            _fill(instance, store, roots)
            if record_default:
                write_default(instance)
        except BaseException:
            if instance not in missing or instance in made:
                _empty(instance)
            for path in reversed(made):
                path.rmdir()
            raise
    except OSError as error:
        raise MealwyrmError(f"cannot create instance {instance}: {error}") from error


def _fill(instance: Path, store: Path | None, roots: Mapping[str, Path]) -> None:
    for name in ("config", "menus", "feedback", "staging"):
        (instance / name).mkdir()
    (instance / SETTINGS_FILE).write_text(_settings(store, roots), encoding="utf-8")
    (instance / "config" / "pantry.conf").write_text(
        _template("pantry.conf"), encoding="utf-8"
    )
    if store is None:
        (instance / "store").mkdir()
        for name in STORE_FILES:
            (instance / "store" / name).write_text(_template(name), encoding="utf-8")
        # Relative, so that it survives a move of the instance.
        aisle = Path("..", "store", "aisle.conf")
    else:
        aisle = store / "aisle.conf"
    (instance / "config" / "aisle.conf").symlink_to(aisle)
    if roots:
        (instance / "recipes").mkdir()
        for name, folder in roots.items():
            (instance / "recipes" / name).symlink_to(folder, target_is_directory=True)


def _empty(directory: Path) -> None:
    for path in directory.iterdir():
        if path.is_dir() and not path.is_symlink():
            shutil.rmtree(path)
        else:
            path.unlink()


def _settings(store: Path | None, roots: Mapping[str, Path]) -> str:
    if roots:
        import_root = f"import_root = {toml_string(next(iter(roots)))}"
        recipe_roots = "\n".join(
            [
                "[recipe_roots]",
                *(f"{name} = {toml_string(str(path))}" for name, path in roots.items()),
            ]
        )
    else:
        import_root = '#import_root = "family"'
        recipe_roots = (
            '#[recipe_roots]\n#family = "~/recipes"\n#friends = "~/friends-recipes"'
        )
    return Template(_template("mealwyrm.toml")).substitute(
        store='#store = "~/mealwyrm-store"'
        if store is None
        else f"store = {toml_string(str(store))}",
        import_root=import_root,
        recipe_roots=recipe_roots,
    )


def _template(name: str) -> str:
    file = resources.files("mealwyrm") / "templates" / name
    return file.read_text(encoding="utf-8")
