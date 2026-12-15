"""Finding the instance to work on, and the user's recorded default."""

import os
import tomllib
from pathlib import Path

from mealwyrm.errors import MealwyrmError
from mealwyrm.paths import absolute_path
from mealwyrm.tomltext import toml_string

HOME_VARIABLE = "MEALWYRM_HOME"
SETTINGS_FILE = Path("config", "mealwyrm.toml")


def default_file() -> Path:
    """Return the file that records the default instance, which may not exist."""
    config = os.environ.get("XDG_CONFIG_HOME")
    base = Path(config) if config else Path.home() / ".config"
    return base.absolute() / "mealwyrm" / "default.toml"


def read_default() -> Path | None:
    """Return the recorded default instance, or None if none is recorded.

    The directory may no longer exist. Raises MealwyrmError if the file is unreadable or
    malformed.
    """
    file = default_file()
    try:
        recorded = tomllib.loads(file.read_text(encoding="utf-8")).get("instance")
    except FileNotFoundError:
        return None
    except (OSError, ValueError) as error:
        raise MealwyrmError(
            f"cannot read the default instance from {file}: {error}"
        ) from error
    if not isinstance(recorded, str) or not os.path.isabs(recorded):
        raise MealwyrmError(
            f"cannot read the default instance from {file}: "
            "it must set `instance` to an absolute path"
        )
    return Path(recorded)


def write_default(instance: Path) -> None:
    """Record `instance`, an absolute path, as the default.

    Raises OSError and leaves the previous record in place if it cannot be written.
    """
    file = default_file()
    file.parent.mkdir(parents=True, exist_ok=True)
    partial = file.with_name(f"{file.name}.{os.getpid()}.tmp")
    try:
        partial.write_text(
            "# The mealwyrm instance used unless another one is selected.\n"
            f"instance = {toml_string(str(instance))}\n",
            encoding="utf-8",
        )
        partial.replace(file)
    except BaseException:
        partial.unlink(missing_ok=True)
        raise


def home_from_environment() -> Path | None:
    """Return the directory `$MEALWYRM_HOME` selects, or None if it is unset or empty."""
    home = os.environ.get(HOME_VARIABLE)
    return absolute_path(home) if home else None


def find_instance(explicit: Path | None = None) -> Path:
    """Return the absolute path of the instance to use.

    That is `explicit`, else `$MEALWYRM_HOME`, else the recorded default.

    Raises MealwyrmError if nothing selects one or the selected directory is not an
    instance. It never falls back to the next choice.
    """
    if explicit is not None:
        chosen, source = absolute_path(str(explicit)), "given explicitly"
    elif (home := home_from_environment()) is not None:
        chosen, source = home, f"from ${HOME_VARIABLE}"
    elif (default := read_default()) is not None:
        chosen, source = default, f"the default in {default_file()}"
    else:
        raise MealwyrmError("no instance is set up; run `mealwyrm init <dir>`")
    if not os.path.exists(chosen):
        raise MealwyrmError(f"instance {chosen} ({source}) does not exist")
    if not os.path.isfile(chosen / SETTINGS_FILE):
        raise MealwyrmError(
            f"{chosen} ({source}) is not an instance: it has no {SETTINGS_FILE}"
        )
    return chosen
