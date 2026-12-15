"""Entry point of the `mealwyrm` command."""

import argparse
from collections.abc import Sequence
from importlib.metadata import version


def main(argv: Sequence[str] | None = None) -> int:
    """Run `mealwyrm` and return its exit status.

    `argv` defaults to the process arguments.

    Raises SystemExit for `--help`, `--version` and usage errors.
    """
    parser = argparse.ArgumentParser(
        prog="mealwyrm", description="Plan a week of dinners that uses up what you buy."
    )
    parser.add_argument(
        "--version", action="version", version=f"%(prog)s {version('mealwyrm')}"
    )
    parser.parse_args(argv)
    parser.print_help()
    return 0
