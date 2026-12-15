"""Checks on recipe roots: named folders of recipes that instances share."""

import os
import re
from collections.abc import Mapping
from itertools import combinations
from pathlib import Path

from mealwyrm.errors import MealwyrmError


def check_root_name(name: str) -> None:
    """Raise MealwyrmError unless `name` can name a recipe root."""
    if not re.fullmatch(r"[A-Za-z0-9_-]+", name):
        raise MealwyrmError(
            f"invalid recipe root name {name!r}: use only letters, digits, '-' and '_'"
        )


def check_root_folders(roots: Mapping[str, Path], instance: Path) -> None:
    """Raise MealwyrmError unless `roots` are usable together in `instance`.

    Every path must be absolute with symbolic links resolved. `instance` need not exist.
    """
    for name, folder in roots.items():
        if not os.path.isdir(folder) or not os.access(folder, os.R_OK | os.X_OK):
            raise MealwyrmError(
                f"recipe root {name!r} is not a readable folder: {folder}"
            )
        if _overlap(folder, instance):
            raise MealwyrmError(
                f"recipe root {name!r} ({folder}) and the instance ({instance}) "
                "must not contain each other"
            )
    for (name, folder), (other_name, other) in combinations(roots.items(), 2):
        if _overlap(folder, other):
            raise MealwyrmError(
                f"recipe roots {name!r} ({folder}) and {other_name!r} ({other}) overlap: "
                "their recipes would be listed twice"
            )


def _overlap(a: Path, b: Path) -> bool:
    return a.is_relative_to(b) or b.is_relative_to(a)
