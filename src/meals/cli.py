"""Entry point of the `meals` command."""

import argparse
from collections.abc import Sequence
from importlib.metadata import version


def main(argv: Sequence[str] | None = None) -> int:
    """Run `meals` and return its exit status.

    `argv` defaults to the process arguments.

    Raises SystemExit for `--help`, `--version` and usage errors.
    """
    parser = argparse.ArgumentParser(
        prog="meals", description="Plan a week of dinners that uses up what you buy."
    )
    parser.add_argument(
        "--version", action="version", version=f"%(prog)s {version('meals')}"
    )
    parser.parse_args(argv)
    parser.print_help()
    return 0
