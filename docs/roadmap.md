# Roadmap

Open milestones, in build order. Format and update rules: `.claude/docs/pipeline.md`
§ Roadmap. Architecture for every milestone: `design.md`.

## M0: Skeleton

Goal: a Python project with a real merge gate, a pinned CookCLI, and an instance
(settings, menus and ratings, separate from recipes and store data) that the tool can create.

**Status:** Tasks task-001, task-002

- [x] task-001: scaffold the project, make `tools/check` real, pin CookCLI
- [ ] task-002: create an instance with `mealwyrm init`, separate from recipes and store data

**Done when:** `tools/check` is green on `main`, contract tests pin CookCLI's JSON shapes,
and `mealwyrm init <dir>` creates an instance.

## M1: Check

**Status:** Planned

- Load and validate `mealwyrm.toml` and `packages.toml`. Add the `--home <dir>` option.
- Recipe roots: read `[recipe_roots]`, keep the links under `recipes/` in step with it (`mealwyrm
  init` creates no `recipes/` when it is given no roots), and resolve short and full recipe names.
  Errors CookCLI would not report: a missing or unreadable root (it skips dangling links silently),
  and roots that overlap, which would list every recipe twice. Reuse the checks behind `mealwyrm
  init --recipes`. Decide what happens to old menus when a root is renamed or removed.
- Store folder: read `store`, and keep the `config/aisle.conf` link in step with it. A missing
  folder or file is an error.
- Keep caches in the instance, never in a recipe root: roots are shared and may be read-only.
- Decide how to support recipes that reference a neighbor as `@./x`. They work in their own
  repository but fail through a link, and one such recipe fails the whole shopping list.
- Test that the settings commented out in the `mealwyrm.toml` starter file match the defaults in
  code: the two would otherwise drift apart silently.
- `mealwyrm check`: the recipe validator plus catalog coverage of every recipe ingredient. The
  validator is `cook doctor validate --strict` (the flag makes errors fail) plus our own checks
  for the mistakes it misses (`.claude/docs/cookcli-contract.md` § Mistakes CookCLI accepts
  silently). M3 reuses it.

**Done when:** `mealwyrm check` reports each class of problem in a fixture instance.

## M2: Shopping list from a hand-written menu

**Status:** Planned

- `cookcli.py` wrappers for recipe and shopping-list JSON, `menu.py`, `shopping.py` (package
  rounding, staples), `render.py` (bulleted Markdown, no tables).
- Pass the store's aisle file with `--aisle`, which fails if it is missing. CookCLI only warns
  about a missing `config/aisle.conf`, and the list loses its sections.
- `units.py`: CookCLI never converts units, so one item can need `g` and `lb` at once.
- `cookcli.py` must surface CookCLI's warnings: some mean a wrong list with exit status 0
  (`.claude/docs/cookcli-contract.md`).
- Failsafe, required: never output a list that has a recipe's name in place of its ingredients
  (`.claude/docs/cookcli-contract.md` § General). Stop with an error naming the recipe instead.
  - Before running `cook shopping-list`, check every recipe reference, including those inside
    recipes: the amount is absent, a plain factor or `%servings`, and a recipe scaled by
    `%servings` has a whole number of `servings`.
  - In the same pass, check that every reference resolves to a recipe inside the instance.
    CookCLI drops one that points outside, ingredients included, and only warns, so the check
    below cannot see it.
  - Afterwards, reject a list item named after a referenced recipe, unless a planned recipe
    uses an ingredient of that name (a `pesto` recipe beside a jar of `pesto`).
  - Test both against the pinned `cook`: if an upgrade changes how the failure looks, the
    second check would stop working silently.

**Done when:** a hand-written `.menu` renders a correct note end to end through CookCLI.

## M3: Single import

**Status:** Planned

- Save to `import_root`, or the root given by `--to`.
- Never overwrite an existing recipe or catalog entry silently: there is no history to recover it
  from. Create the file exclusively, because another account may import into the same root.
- New recipe files follow the user's umask so that other accounts can read them. Python's
  `tempfile` creates files only their owner can read, and a rename keeps that.
- Accepted catalog entries go to the shared store folder. Another account may be writing there, so
  lock it, re-read before writing, and keep the file readable and writable for others. M6's
  package corrections need the same.
- Recipes from a cloned repository, or imported with a different store, have ingredients that this
  store's catalog lacks. Decide how to offer those entries, since no import ran here.
- Validation reuses M1's recipe validator, and the prompt asks for what it enforces.
- Extract (recipe-scrapers, file and stdin passthrough), prompt, `llm.py` running
  `llm_command`, `--manual`, validation with one retry, review in `$EDITOR`.
- Verify early that `claude -p`, logged in with a Pro plan, can read image and PDF files.

**Done when:** `mealwyrm import` adds a valid recipe and catalog entries from each source type,
tested with a fake `llm_command`.

## M4: Bulk import and review

Fast-follow to M3, needed to seed the recipe collection before real use.

**Status:** Planned

- `mealwyrm import --bulk` drafts into `staging/` with proposed catalog entries deduplicated.
- `mealwyrm review` walks drafts one at a time and can resume.

**Done when:** a list of URLs becomes reviewed recipes in one resumable session.

## M5: Planner core

**Status:** Planned

- Hard filters, waste score, randomized greedy fill plus local search, perishable ordering.
  UI-independent.
- The weeknight limit needs our own parser for `time`, which CookCLI returns as written.

**Done when:** property tests show constraints always hold and the search never scores worse
than its greedy start.

## M6: Plan file and editor loop

**Status:** Planned

- `model.py` plan operations, `planfile.py` strict parser and renderer, generic `editor.py`
  loop, `mealwyrm plan` writing `.menu` and the note.

**Done when:** golden tests cover every plan-file error class and the accept and abort paths.

## M7: Batches and overrides

**Status:** Planned

- `xN`, `pN`, `leftovers`, automatic batch suggestions under the configured cap.

## M8: Carryover and feedback

**Status:** Planned

- `pantry.py` carryover with expiry, the "Probably have" section, the "Last time" section,
  `mealwyrm rate`.

## M9: Polish

**Status:** Planned

- `cook server` links; the README's server setup needs `--host` and `--cors-origin`
  (`.claude/docs/cookcli-contract.md` § `cook server`).
- `--out-dir`, error-message pass, a user README.
