"""Conversion of paths given by the user."""

import os
from pathlib import Path

from mealwyrm.errors import MealwyrmError


def absolute_path(text: str, *, expand_user: bool = False) -> Path:
    """Return `text` as an absolute path with symbolic links resolved.

    The path need not exist. `expand_user` expands a leading `~`.

    Raises MealwyrmError if `text` is empty or is not valid UTF-8, which TOML requires.
    """
    if not text:
        # Path("") is the current directory, so an unset shell variable would select it.
        raise MealwyrmError("a path is empty")
    try:
        text.encode()
    except UnicodeEncodeError:
        raise MealwyrmError(f"path is not valid UTF-8: {text!r}") from None
    return Path(os.path.realpath(os.path.expanduser(text) if expand_user else text))
