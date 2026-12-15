"""Pins the CookCLI JSON that `mealwyrm` reads.

The shapes are described in .claude/docs/cookcli-contract.md.
"""

import json
import subprocess
from pathlib import Path
from typing import Any

import pytest

from install_cookcli import COOK

DATA = Path(__file__).parent / "fixtures" / "data"


# Any: the result is external JSON, and these tests are what check its shape.
def cook_json(*args: str) -> Any:
    if not COOK.exists():
        pytest.fail("the pinned CookCLI is not installed; run tools/install_cookcli.py")
    result = subprocess.run(
        [COOK, *args, "-f", "json"],
        cwd=DATA,
        capture_output=True,
        text=True,
        check=True,
    )
    return json.loads(result.stdout)


def number(value: float) -> dict[str, object]:
    return {"type": "number", "value": {"type": "regular", "value": value}}


def ingredient_amounts(recipe: Any) -> dict[str, tuple[object, object] | None]:
    """Map each ingredient name to its raw (value, unit), or None without a quantity."""
    return {
        item["name"]: (item["quantity"]["value"], item["quantity"]["unit"])
        if item["quantity"] is not None
        else None
        for item in recipe["ingredients"]
    }


def test_recipe_metadata() -> None:
    metadata = cook_json("recipe", "recipes/bean-chili.cook")["metadata"]["map"]
    assert metadata["servings"] == 4
    assert isinstance(metadata["servings"], int)
    assert metadata["time"] == "1 hour 10 minutes"
    assert metadata["tags"] == ["batch", "stew"]


def test_recipe_without_time_or_tags() -> None:
    metadata = cook_json("recipe", "recipes/plain-rice.cook")["metadata"]["map"]
    assert metadata == {"title": "Plain Rice", "servings": 2}


def test_recipe_ingredients() -> None:
    assert ingredient_amounts(cook_json("recipe", "recipes/bean-chili.cook")) == {
        "yellow onions": (number(2), None),
        "carrots": (number(400), "g"),
        "olive oil": (number(2), "tbsp"),
        "ground beef": (number(1), "lb"),
        "cumin": (number(2), "tsp"),
        "salt": None,
        "sour cream": (number(0.5), "cup"),
    }


def test_range_quantity() -> None:
    value = {
        "type": "range",
        "value": {
            "start": {"type": "regular", "value": 1},
            "end": {"type": "regular", "value": 2},
        },
    }
    amounts = ingredient_amounts(cook_json("recipe", "recipes/plain-rice.cook"))
    assert amounts["rice"] == (value, "cup")


def test_scaled_recipe() -> None:
    recipe = cook_json("recipe", "recipes/bean-chili.cook:2")
    assert recipe["metadata"]["map"]["servings"] == 8
    amounts = ingredient_amounts(recipe)
    assert amounts["carrots"] == (number(800), "g")
    assert amounts["sour cream"] == (number(1), "cup")
    assert amounts["salt"] is None


def test_menu_shopping_list() -> None:
    categories = cook_json("shopping-list", "menus/2026-12-14.menu")
    # Order matters: it is the order of store sections in aisle.conf.
    names = [category["category"] for category in categories]
    assert names == ["produce", "meat", "dairy", "other"]
    amounts = {
        category["category"]: {
            item["name"]: [
                (quantity["value"], quantity["unit"]) for quantity in item["quantity"]
            ]
            for item in category["items"]
        }
        for category in categories
    }
    assert amounts == {
        "produce": {
            "carrots": [(number(800), "g"), (number(1), "lb")],
            "yellow onions": [(number(5), None)],
        },
        "meat": {"ground beef": [(number(2), "lb")]},
        "dairy": {"sour cream": [(number(1), "cup"), (number(60), "ml")]},
        "other": {"vegetable stock": [(number(750), "ml")]},
    }
