# CookCLI contract

What `mealwyrm` may rely on from the `cook` binary, observed with CookCLI 0.43.0. The pin is
`VERSION` in `tools/install_cookcli.py`; re-check this file when it changes.
`tests/test_cookcli_contract.py` pins the JSON shapes, using the instance in
`tests/fixtures/data/`.

## General

- JSON goes to stdout and warnings go to stderr. Several warnings below mean the output is
  wrong for our purposes while the exit status is still 0, so a wrapper must not discard
  stderr.
- `cook recipe` and `cook shopping-list` exit 1 on a recipe that does not parse.
- Only `cook shopping-list` exits 1 on a reference to a missing recipe. `cook recipe` exits
  0 without a warning and returns the reference as an ingredient whose `reference` is not
  null.
- `cook doctor validate --strict -b <instance>` is the command to validate recipes and menus.
  It exits 1 on parse errors, missing references, ignored front matter and an unsupported
  `servings` value. Without `--strict` it reports the same problems but exits 0. Its report
  is text only, with no JSON output.
- `--strict` does not catch a menu reference that cannot be scaled, such as a recipe without
  `servings` or `{8 servings}` typed for `{8%servings}`. Only `cook shopping-list` warns, and
  it lists the recipe's name in place of its ingredients, so treat that warning as an error.

## Base directory, links and references

The base directory is the one `cook` runs in, or `--base-path`. For `mealwyrm` it is the instance.

- `cook shopping-list`, `cook doctor validate` and `cook server` follow links in the base
  directory. Recipes with the same name in different linked folders stay distinct.
- A dangling link to a recipe folder is skipped without a warning.
- A menu reference by absolute path lists the path as an item, with exit status 0. One that leaves
  the base directory through `../` is not found.
- In a recipe, `@./x` is relative to the base directory and `@../x` to the recipe's own file. A
  recipe that uses `@./x` for a neighbor in its own repository works there and fails with "Recipe
  not found" through a link.
- In a recipe, a `@../x` that leaves the base directory is dropped from the shopping list with its
  ingredients. The exit status is 0 and only a warning says so; `cook doctor validate --strict`
  exits 1.

## Mistakes CookCLI accepts silently

`cook doctor validate --strict` and `cook recipe` accept each of these without a warning, so
our recipe validator must detect it:

- **Unclosed or stray brace.** `@rice{1%kg` loses the amount. In `@rice{1%kg and @salt{}`,
  the unit becomes `kg and @salt{` and salt disappears.
- **Missing braces on a multi-word name.** `@sour cream` is the ingredient `sour`.
- **Amount that is not a plain number.** `{200g}`, `{200 g}`, `{1½%kg}` and `{1,5%kg}` become
  `text` values, which never scale or add up. Text is legitimate only for amounts such as
  `some`.
- **Missing `servings`.** The recipe parses, but a menu cannot scale it (see below).

## `cook recipe <file>[:<factor>] -f json`

- `metadata.map` holds the front matter as written. Only `servings` is rescaled by the
  factor.
  - `servings: 4` is an integer. `servings: 4-6 people` stays a string and only warns.
  - `time` is not parsed: `1 hour 10 minutes` is a string and `35` is an integer.
  - `tags: [a, b]` is a list, but `tags: a, b` is one string.
  - `source.url: x` is the flat key `source.url`; a nested `source:` block is an object.
  - A missing key is absent, not null.
- `ingredients[]` has `name` and `quantity`. `quantity` is null for `@salt{}`, otherwise
  `{value, unit, scalable}`, with `unit` null for a bare count.
- `quantity.value` is tagged by `type`:
  - `number`: `{"type": "number", "value": {"type": "regular", "value": 2.0}}`. Fractions
    such as `1/2` arrive as decimals.
  - `range`: `value` holds `start` and `end`, each shaped like the inner number value.
  - `text`: `value` is a string, for amounts such as `@thyme{some}`.
- Scaling multiplies numbers and ranges. Text and fixed quantities (`{=2%tsp}`) have
  `scalable: false` and do not change.
- An ingredient used twice appears as two entries; sum them instead of keying by name.
- Ingredient names are as written in the file. Aisle synonyms apply only to the shopping
  list.

## `cook shopping-list <file.menu> -f json`

- Accepts a `.menu` file. Run it from the instance, or pass `--base-path`; either way
  it reads `config/aisle.conf` and `config/pantry.conf` there.
- A menu refers to a recipe as `@./recipes/<slug>{8%servings}`, relative to the
  base directory, and the quantity scales the recipe to that many servings, fractions included.
  `{2}` is a plain factor and `{}` is the recipe as written.
- A recipe without a whole number of `servings` cannot be scaled by `%servings`. The list
  then contains the recipe's name as an item in place of its ingredients, with exit status 0
  and a warning.
- Output is a list of `{category, items[]}`, and each item is `{name, quantity[]}`.
  `quantity[]` entries are `{value, unit}` with `value` shaped as above; the list is empty
  for an item with no amount.
- Categories follow `aisle.conf` order, and unlisted ingredients land in `other`. A synonym
  (`yellow onions | onions`) is merged under the first name on its line.
- **No unit conversion.** Amounts are summed only within the same unit: `g` and `lb`, and
  even `g` and `kg`, stay separate entries of one item. `units.py` must normalize.

## `config/aisle.conf`

- Comments start with `//`. A `#` line is read as an ingredient.
- If the file is missing, or is a dangling link, CookCLI only warns and every item lands in
  `other`. A missing file given with `--aisle` exits 1.

## `config/pantry.conf`

- Staples are `staples = ["salt", "olive oil"]`, which removes the items from the list
  whatever their amount. `salt = true` under `[staples]` is rejected with a warning and the
  item stays on the list.
- An item with a quantity is subtracted when its unit matches the recipe's exactly.
  Otherwise the item stays on the list at its full amount, with a warning.
- Section names are free, so carryover can live in `[leftovers]` as
  `carrots = { quantity = "300%g", bought = "2026-12-01", expire = "2026-12-20" }`. Any
  attribute CookCLI does not know is ignored with a warning.

## `cook server`

- A recipe page is `/recipe/<path in the instance without .cook>`, for example
  `/recipe/recipes/bean-chili`. `?scale=2` is accepted.
- It listens on 127.0.0.1 unless given `--host`. A request that uses a host name rather
  than an IP address also needs that origin allowed, as in
  `--cors-origin http://server:9080`, or the server answers 403.
