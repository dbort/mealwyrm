"""Entry point of the `mealwyrm` command."""

import argparse
import sys
from collections.abc import Sequence
from importlib.metadata import version

from mealwyrm.errors import MealwyrmError
from mealwyrm.init import init_instance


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
    commands = parser.add_subparsers(dest="command", metavar="<command>")
    init = commands.add_parser(
        "init",
        help="create an instance: settings, menus and ratings",
        description="Create an instance, which holds one household's settings, menus and "
        "ratings.",
    )
    init.add_argument("dir", metavar="<dir>", help="a new or empty directory")
    init.add_argument(
        "--store",
        metavar="<store dir>",
        help="use this existing folder of package sizes and store aisles "
        "(default: create one in the instance)",
    )
    init.add_argument(
        "--recipes",
        metavar="<name>=<folder>",
        action="append",
        default=[],
        help="use this folder of recipes under this name; repeat for more folders "
        "(imports go to the first)",
    )
    args = parser.parse_args(argv)
    if args.command is None:
        parser.print_help()
        return 0
    try:
        messages = init_instance(args.dir, args.store, args.recipes)
    except MealwyrmError as error:
        print(f"mealwyrm: error: {error}", file=sys.stderr)
        return 1
    print("\n".join(messages))
    return 0
