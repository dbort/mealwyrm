# Design

Architecture for the requirements in `requirements.md`; the reasons behind them are in
`decisions.md`, and milestones in `roadmap.md`. Default values below are proposals until code
defines them; from then on, code owns each value and this doc names where it lives.

## 1. Shape of the system

```
laptop ──ssh -t──▶ server
                    ├─ mealwyrm (Python CLI, our code)
                    │    ├─ calls ─▶ cook (CookCLI, pinned)      parse/scale/list/aisle/doctor
                    │    └─ calls ─▶ llm_command (claude -p)     import only
                    ├─ cook server ─▶ phone/tablet in kitchen  (reads the instance)
                    ├─ instance: settings, menus, ratings
                    └─ shared by instances: recipe roots, store folder
```

Rule of thumb: if CookCLI can do it, shell out to CookCLI. Our code = planner + plan file +
package rounding + unit conversion + Markdown + import glue. Read
`.claude/docs/cookcli-contract.md` before writing code that calls `cook` or reads its output: it
accepts several mistakes silently.

## 2. Data layout

Data lives in three kinds of folder, so that several instances, possibly in different user
accounts, can share recipes and store data:

- An **instance** holds what belongs to one household or account: settings, diet rules, staples,
  menus, ratings and import drafts. `mealwyrm init` creates it.
- A **store folder** holds what depends on where people shop: package sizes and store aisles. An
  instance uses exactly one and cannot override single entries, so a corrected size reaches
  everyone. Someone who shops elsewhere uses another store folder.
- A **recipe root** is a folder of recipes, and an instance can use several. `mealwyrm` writes only
  imported recipes there, never caches or other files, and leaves the git state of a root that is a
  repository to the user.

```
<instance>/
  config/
    mealwyrm.toml               # ours: settings
    pantry.conf                 # CookCLI: staples list + [leftovers] (carryover, dated)
    aisle.conf                  # link to the store folder's aisle.conf
  recipes/<name>                # link to each recipe root; absent without roots
  menus/YYYY-MM-DD.menu         # accepted weekly plans (Cooklang .menu) = history
  feedback/YYYY-MM-DD.toml      # made/missed/rating/notes for that week
  staging/                      # bulk-import drafts awaiting review
  store/                        # the store folder, unless `store` names another

<store folder>/
  packages.toml                 # ours: package catalog
  aisle.conf                    # CookCLI: store sections + synonyms (canonical names)

<recipe root>/**/*.cook         # Cooklang, one recipe per file (slug filenames)
```

The starter files in `src/mealwyrm/templates/` document each format and list every setting.

### Finding the instance

A command uses the directory given with `--home`, else `$MEALWYRM_HOME`, else the user's default
instance. The first `mealwyrm init` records the default in a file in the user's config directory
(`default_file` in `instance.py`), because `ssh server mealwyrm plan` often does not load the
shell profile that would set a variable.

### Paths and links

- In `mealwyrm.toml`, `store` names the store folder; unset means `store/` in the instance.
  `[recipe_roots]` maps a name to each root's folder (`family = "~/recipes"`). Paths may start with
  `~`, and a relative path is relative to the instance.
- Subfolders of a root are searched, so one root can hold many cloned repositories. Roots must not
  overlap each other or the instance.
- The links exist because CookCLI reads one directory tree: `cook server` and `cook doctor` look
  for aisles only in `config/aisle.conf`. `mealwyrm` manages everything in `recipes/`, which never
  holds recipe files.

### Recipe names and the import target

- A recipe's full name is `<root>/<path in the root>`. Saved menus and feedback use it, so a root's
  folder can move without breaking them. The plan file uses the short file name while that is
  unique; an ambiguous short name is an error that lists the choices.
- Imports go to the root named by `import_root`, or by `--to` for one import, and never to any
  other root. Neither is needed with one root.

## 3. Python package layout (`mealwyrm/`)

| Module | Responsibility |
|---|---|
| `cli.py` | argparse entry point; subcommands below |
| `init.py`, `templates/` | create an instance from the starter files |
| `instance.py` | find the instance; the recorded default |
| `roots.py` | checks on recipe root names and folders |
| `config.py` | load/validate the instance's `mealwyrm.toml` and the store's `packages.toml` (tomllib; tomlkit for writes) |
| `cookcli.py` | the ONLY place that runs `cook`; typed wrappers + JSON parsing |
| `recipes.py` | recipe index: metadata + per-serving ingredient amounts (via `cook recipe -f json`), cached by mtime; the recipe validator shared by `check` and `import` |
| `units.py` | quantity parsing (`400%g`), conversion of CookCLI's unnormalized amounts to a package's unit, using catalog `each`/`cup` |
| `catalog.py` | package lookup, best package combo for a need, `contains`, keeps_days |
| `waste.py` | waste score for a set of (recipe, servings) |
| `planner.py` | constraint filtering + local search; UI-independent |
| `model.py` | **UI-independent plan model + operations** (keep/swap/skip/cook/leftovers/xN/pN/package fix/regen). Future web UI reuses this. |
| `planfile.py` | render plan model → text; **strict parser** text → ops (errors w/ line numbers) |
| `editor.py` | generic `$EDITOR` loop: write file, open, parse, on error re-open with `# ERROR` comments; empty = abort; unchanged = accept |
| `menu.py` | write `.menu` files; read history for recency |
| `shopping.py` | CookCLI list → package rounding → staples removed → "probably have" from carryover |
| `pantry.py` | read/write `pantry.conf` carryover (dated; expire by keeps_days) |
| `feedback.py` | "last time" section + `rate`; per-week TOML |
| `render.py` | Markdown note (bullets only, no tables), links to cook server |
| `ingest/` | `extract.py` (recipe-scrapers, PDF/image passthrough), `llm.py` (runs `llm_command`, JSON in/out, `--manual`), `prompt.md`, `review.py` |

Dependencies: `recipe-scrapers`, `requests`, `tomlkit`. `pyproject.toml` owns the minimum Python
version and the dev tools.
External binaries: CookCLI (pinned version, installed by a setup script), `claude` (optional).

## 4. Commands

```
mealwyrm init <dir> [--store DIR] [--recipes NAME=DIR]...          # create an instance
mealwyrm plan [--people N] [--week YYYY-MM-DD] [--out-dir DIR]   # editor loop → .menu + note
mealwyrm import <url|file|-> [--manual] [--to ROOT]                # single import, editor review
mealwyrm import --bulk <file-of-urls|dir>                          # fast-follow: drafts → staging/
mealwyrm review                                                    # fast-follow: walk staging/ drafts
mealwyrm rate <recipe> <1-5> ["note"]
mealwyrm check                                                     # recipe validator + catalog checks
mealwyrm note [--week ...] [--out-dir DIR]                         # re-render an accepted week
```

Every command except `init` takes `--home DIR` to select an instance.

## 5. The planner (the novel part)

**Inputs:** candidate recipes (after hard filters), open slots (nights not `keep`/`skip`/
`leftovers`), fixed meals, carryover inventory, catalog, config.

**Hard filters:** diet exclusions (ingredient; category via `contains`, unknown ingredient fails
closed when category rules active), recency (in last `recency_weeks` of `menus/`), weeknight time
limit, `swap +tag` constraint for that slot, not already in plan.

**Waste score** for a full week:
1. Sum needed quantity per ingredient across all meals (servings = people × multiplier),
   minus usable carryover.
2. For each catalog ingredient: choose the package combination covering the need with least
   leftover (small knapsack over ≤3 sizes; brute force).
3. Leftover counts as waste only if `keeps_days` < `perishable_horizon_days`; score =
   Σ leftover / package size (fraction of a package wasted). Non-catalog ingredients: 0.
4. + dislike penalties. Unused batch portions are never waste (freezer).

**Search:** seeded randomized greedy fill + local search (for each open slot try candidates,
accept improvements; a few random restarts; keep best). Batches: `batch`-tagged recipes may
occupy cook-night + next-night `leftovers`, up to `batch_cap_per_week`. Randomness (new seed per
`regen`) gives variety; recency rule prevents repeats. Expected scale (hundreds of recipes,
≤7 slots) ⇒ well under a second.
- Upgrade path if quality is poor: exact ILP (PuLP/CBC): the package rounding is linear with
  integer package counts. Not v1.

**Post-pass:** perishable ordering: stable sort of movable nights by min `keeps_days` of their
perishable ingredients; `keep`/`cook`/`leftovers` positions and leftovers-after-cook constraints
preserved.

**`swap`:** replace slot with best-scoring candidate not previously offered for that slot this
session.

## 6. Plan-file grammar (strict)

```
# comments anywhere; blank lines ignored
[Last time section, optional]
made    <recipe> [1-5] [# note]
missed  <recipe>
[Week section: exactly 7 night lines, in order Mon..Sun]
keep      <recipe> [xN] [pN]
swap      <recipe> [+tag ...] [pN]
cook      <recipe> [xN] [pN]
leftovers <recipe> [pN]
skip
[Packages section]
package   <ingredient> <qty%unit>[,<qty%unit>...]
```
Errors (each with line number, re-shown as `# ERROR:` comments at top): unknown verb/recipe/tag/
ingredient, ≠7 night lines, `leftovers` before its cook night / beyond keep window / exceeding
portions, malformed token, edited header/section markers, package line for ingredient not in list.

## 7. Weekly flow (`mealwyrm plan`)
1. Load config, recipes, catalog, carryover (drop expired), history.
2. If last accepted week is recent and has no feedback: include "Last time" section.
3. Plan → render file → editor loop (§6). Changes ⇒ apply ops via `model.py` → re-plan open
   slots → re-open. Unchanged save ⇒ accept.
4. On accept: write `menus/<date>.menu`; feedback; update carryover in `pantry.conf`;
   `cook shopping-list` (JSON) on the menu with a staples-only pantry → `shopping.py` →
   `render.py` → stdout / `--out-dir`.

## 8. Import flow (`mealwyrm import`)
1. Extract: URL → fetch + `recipe-scrapers` (`wild_mode` fallback → raw text). File/stdin → pass.
2. Prompt (`ingest/prompt.md`): Cooklang rules (from cooklang.org/llms.txt), existing catalog
   names + aisle sections + tags, required JSON output:
   `{ "slug", "cook": "<.cook text>", "catalog": {<new entries TOML>}, "aisle": {...} }`.
3. Run `llm_command` (stdin prompt; images/PDFs via file path + narrowly allowed Read tool) or
   `--manual` (print prompt, read pasted reply).
4. Validate: the recipe validator on a temp dir + catalog coverage + TOML parse. The validator
   runs `cook doctor validate --strict` and adds our own checks for the mistakes it misses
   (`.claude/docs/cookcli-contract.md` § Mistakes CookCLI accepts silently). One retry with
   errors appended.
5. Review in editor: recipe text + proposed catalog/aisle entries in one file; strict re-validate.
6. Write the recipe to the import root and the approved entries to the store folder.

Bulk (fast-follow): run steps 1–4 for each source into `staging/` (dedupe proposed catalog entries
across drafts); `mealwyrm review` walks drafts one at a time (resumable).

## 9. Testing
- **CookCLI contract tests**: run pinned `cook` against fixture recipes; assert JSON shape
  (fails loudly on upgrade).
- **Plan-file parser**: golden tests for valid files and for every error class.
- **Planner**: property tests: constraints never violated; waste score never worse than the
  initial greedy; deterministic for a fixed seed.
- **Waste/packages**: unit tests for package-combo selection and conversions.
- **Import**: fake `llm_command` (script returning canned JSON) → full pipeline without an LLM.
- Fixture instance with ~10 recipes + catalog under `tests/fixtures/`.

## 10. Open implementation questions
- CookCLI's JSON shapes, `.menu` support, units, server URLs and `pantry.conf` rules are
  settled in `.claude/docs/cookcli-contract.md`.
- `claude -p` with Pro login: reading images/PDFs; JSON output wrapper format; timeouts.
- Plan file: allow day labels as comments for readability (e.g. `keep x  # Mon`), regenerated,
  ignored by parser?
