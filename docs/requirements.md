# Requirements

_Status legend: ✅ confirmed by user · 💭 assumed / proposed, not yet confirmed_

## Core goal
- ✅ Generate a week's worth of **dinners** for a **specified number of people**.
- ✅ Produce a consolidated **shopping list** for the week.
- ✅ **Minimize food waste**: prefer recipe combinations that together use up ingredients sold in
  larger packages (e.g. a bunch of cilantro, a tub of sour cream, a 2 lb bag of carrots).
- ✅ Maintain a **local recipe collection** that grows over time.
- ✅ Adding new recipes should be **easy** (low friction).
- ✅ It's a **personal** tool (single household).

## Recipe collection
- ✅ The user never hand-writes structured recipe files.
- ✅ **Ingestion** is done by an agent/LLM: input is a URL, PDF, or free text, and output is the
  canonical recipe format.
- ✅ Import sources: URL, cookbook-page photo, PDF, pasted text (stdin). Command:
  `mealwyrm import <url|file|->`.
- ✅ Pipeline: extract (URL via `recipe-scrapers`, fallback page text) → **one** LLM call
  (not an agent loop) producing `.cook` + draft catalog entries + `batch` tag, given Cooklang
  LLM guidance and existing catalog/aisle names → validate (recipe validator + catalog check, one
  retry) → review/approve in `$EDITOR` (strict; empty = abort) → save.
- ✅ LLM backend: user has Claude **Pro only (no API key)**. Pluggable `llm_command`; default
  `claude -p` (Claude Code CLI, logged in with Pro on the server; not `--bare`). Manual
  copy/paste fallback (`--manual`). Build-time check: image/PDF reading via `claude -p`.
- ✅ **Bulk import = fast-follow right after single import** (needed to seed the DB before real
  use). Not planned: "suggest new recipes".
- ✅ **Code-based validator** checks every ingested or edited recipe against the format/schema and
  reports problems clearly.
- ✅ Recipe store is **machine-first** (designed for the tool/agent), **human-readable second**.
  Not an Obsidian vault.
- ✅ Recipes live in one or more **recipe folders**, separate from settings and menus. Several
  household members or accounts can share them, and a folder may be someone else's repository.
- ✅ Recipe format: **Cooklang** (`.cook`), one file per recipe. Ingredient lists are derived by
  parsing; no separate ingredient list or DB (a DB index is an optional later optimization).
- ✅ Any data files we own use **TOML** (preferred over YAML).
- ✅ Package-size/shelf-life data: our own `packages.toml` in the store folder (see catalog section).

## Configuration
- ✅ `config/mealwyrm.toml` (TOML): default people, batch cap per week, recency weeks, weeknight
  time limit, diet rules, `llm_command`, `cook server` base URL, etc. Nothing hard-coded that the
  user might reasonably want to tune.

## Recipe metadata
- ✅ Cooklang canonical keys only: `title`, `servings` (required), `time`, `source.url`, `tags`
  (incl. `batch`), optional `cuisine`/`course`/`difficulty`.
- ✅ Ratings / last-cooked are derived (feedback log, past menus), never stored in recipes.

## Scope
- ✅ v1: data layout + config + pinned CookCLI; `import` (+ `--manual`); `plan` (planner, editor
  loop, batches, overrides, skip, perishable sort, last-time feedback); shopping list (packages,
  probably-have, carryover); Markdown output (stdout / `--out-dir`, `cook server` links); `rate`;
  `check`.
- ✅ Fast-follow (before real use): bulk import.
- ✅ Later: ratings-aware planning, web/mobile UI, laptop-side sync, nutrition/macros.
- ✅ Never: cost tracking, breakfast/lunch, multi-user, per-person/frequency/day-of-week rules.

## Guiding principles
- ✅ **Minimize custom code; reuse existing standards and tools** (Cooklang ecosystem,
  `recipe-scrapers`, etc.). Only write code for the genuinely novel part (waste-aware planning).
- ✅ Deterministic code over agents; LLM only for ingestion/normalization.

## Ingredient / package catalog
- ✅ `packages.toml` (TOML, Cooklang `%` quantity syntax): per ingredient, purchasable
  `packages`, conversions (`each`, `cup`, …) for count/volume → weight, `keeps_days`.
- ✅ One store per instance, with one set of package sizes. Instances that shop at the same store
  share it, so a corrected size reaches everyone.
- ✅ Staples (salt, oil, spices) live in Cooklang `pantry.conf`; excluded from waste scoring.
- ✅ Ingredient with no catalog entry ⇒ buy exact amount, no waste penalty (graceful degradation).
- ✅ On import, the LLM proposes catalog entries for new ingredients; **user approves/edits in the
  tool's UX**.
- ✅ User can correct an unobtainable package size at any time (e.g. while reviewing a list);
  the tool updates the catalog and offers to recompute the list or re-plan.

## UX principles
- ✅ Storage is **hidden**. Users never review diffs or commits.

## Deployment & storage
- ✅ All data is on the server, split three ways (layout: `design.md` § 2):
  - an **instance** per household or account: settings, diet rules, staples, past `.menu` files,
    feedback logs, import drafts;
  - **recipe folders**, which hold only recipes;
  - a **store folder**: package sizes and store aisles.
- ✅ Several instances, possibly in different user accounts, can share recipe folders and a store
  folder.
- ✅ `mealwyrm init <dir>` creates an instance. The first one is the user's default.
- ✅ Backup is left to the server. No multi-device sync in v1.
- ✅ `cook server` serves an instance, including its recipe folders.
- 💭 Later maybe: laptop-side CLI that syncs with the server.

## Planning
- ✅ Review happens by editing a generated **plan file in `$EDITOR`**, `git rebase -i` style
  (reorder, delete, tag/verb lines). No interactive command prompt.
- ✅ **Strict parsing** of the edited file: any unexpected change ⇒ clear error, no guessing.
- ✅ Plan file: 7 night lines (order = Mon→Sun); verbs `keep`, `swap <recipe> [+tag]`, `skip`,
  `cook <recipe>`, `leftovers <recipe>`; per-line tokens `xN` (batch) and `pN` (people); header shows waste estimate; `package <ingredient> <size>` lines editable.
- ✅ Loop: save → strict validate (errors ⇒ reopen with error comments) → re-plan non-`keep`
  nights if anything changed and reopen → unchanged save = accept (write `.menu` + Markdown) →
  empty file = abort.
- 💭 Deleting a night line is an error (use `skip`); lines not day-labelled. (Defaults; tweakable.)
- ✅ Plan operations (swap/keep/skip/cook/package-correct/regenerate) live in a **UI-independent
  core**; the editor file is one front end. Future web/mobile UI should reuse the same core.

## Planning constraints
- ✅ No recipe repeated if cooked in the last N weeks (config, default 3); history = past `.menu`s.
- ✅ **No** within-week ingredient/protein variety rule (repetition is fine and helps waste).
- ✅ Weeknight max cooking time (config, default 45 min) from `time` metadata; missing ⇒ allowed.
- ✅ Household-wide dietary rules (config), generic mechanism, three kinds only:
  1. hard **ingredient** exclusion; 2. hard **category** exclusion via catalog `contains` tags
  (e.g. meat, gluten, shellfish; LLM fills conservatively; unknown ingredients fail closed when a
  category rule is active); 3. soft **dislike** (score penalty).
- ✅ Planner fills all 7 nights by default.

## Ratings & feedback
- ✅ Ratings 1–5 (optional) + optional free-text note per cooked recipe.
- ✅ Captured in a "Last time" section at the top of the next plan file:
  `made <recipe> [rating] [# note]` / `missed <recipe>`; omitted if last plan is stale.
- ✅ `missed` corrects carryover (long-keepers → "probably have"; perishables assumed spoiled).
- ✅ Ad-hoc command: `mealwyrm rate <recipe> <1-5> ["note"]`.
- ✅ Stored in a per-week TOML feedback log beside the `.menu`; recipes stay content-only.
- 💭 Planner use deferred (prefer high-rated, exclude ≤2, show past notes).

## Waste model
- ✅ Waste = leftover fraction of each bought package **that will spoil** (per `keeps_days`)
  before plausible reuse. Long-keeping leftovers are not waste. **No cost/price data.**
- ✅ Leftovers that keep are **carried over** (start: written to `pantry.conf` with a date on
  accept). Must tolerate irregular use: entries expire by `keeps_days`; don't trust old data.
- ✅ Perishables early in the week via a simple post-plan sort (most perishable first; fixed
  nights don't move). No optimizer changes.
- ✅ Shopping list shows carried-over items in a **"Probably have (left over from <date>)"**
  section rather than removing them; stale entries (past `keeps_days`) are dropped.

## Batch cooking
- ✅ Some meals (stews, soups, curries) can be cooked as a larger batch and eaten as leftovers on
  later nights.
- ✅ Batchable recipes carry a `batch` tag (Cooklang metadata); import agent proposes it.
- ✅ Planner **suggests batches automatically**, up to a **configurable per-week cap** (default 1).
- ✅ Plan file: multiplier token `xN` (ASCII) on the cook line; `leftovers <recipe>` lines;
  default placement = next night. User may change `x2`→`x3`; tool rescales.
- ✅ Leftovers lines are optional: extra portions may be frozen and **don't count as waste**.
- ✅ Strict checks: leftovers count ≤ N−1, after the cook night, within the cooked dish's keep
  window (default 4 days).

## Per-meal overrides
- ✅ Override number of people for a single night (company over): token `pN` (e.g. `p5`).
- ✅ `xN` = N × that night's people; each `leftovers` line consumes its own night's people count;
  error if leftovers need more portions than cooked.
- ✅ Servings for a cook line = people × multiplier → `.menu` `{servings}` → CookCLI scales.

## Weekly output note
- ✅ Markdown, **bulleted lists only, no tables** (readable raw and on portrait mobile).
- ✅ Printed to **stdout** by default; `--out-dir <dir>` writes `<YYYY-MM-DD> Meals.md` there.
- ✅ Sections: dinners (day, recipe, people, `xN`/leftovers/skip, short notes such as past
  feedback), shopping list, expected leftovers.
- ✅ No recipe method/steps in the note (v1).

## Shopping list
- ✅ Grouped by store aisle (CookCLI `aisle.conf`), Obsidian checkboxes `- [ ]`.
- ✅ Each item shows the **package(s) to buy**, plus the needed amount when less than a package.
- ✅ "Probably have (left over from <date>)" section for carried-over items.

## Cooking view
- ✅ Use **CookCLI `cook server`** (web UI) for reading recipes while cooking; scale on the page.
- ✅ Hosted on the user's always-on **Linux server**.
- ✅ Weekly note links each dinner to its recipe on that server (configurable base URL).
- 💭 Later maybe: pre-scaled Markdown exports per night next to the weekly note.

## Architecture
- ✅ Python CLI `mealwyrm`. Subcommands: `init`, `plan`, `import`, `rate`, `check` (+ helpers; see
  `design.md` § 4).
- ✅ `plan` writes a standard Cooklang **`.menu`** file for the week (editable by hand).
- ✅ **CookCLI** (pinned version) handles shopping-list aggregation, scaling, aisle grouping
  (`aisle.conf`), pantry subtraction (`pantry.conf`), syntax validation.
- ✅ Our code: waste-aware planner, unit conversion, recipe checks CookCLI lacks, package rounding
  on top of CookCLI's list, Markdown output, ingestion glue (`recipe-scrapers` → LLM →
  validator).
- ✅ Contract test guarding CookCLI JSON output shape.

## Interface / form factor
- ✅ **Command-line tool**, running on the user's **Linux server**, used over SSH from the laptop
  (`ssh -t server mealwyrm plan`). `$EDITOR` runs server-side.
- ✅ Weekly output (meal plan + shopping list) is **Obsidian-compatible Markdown**, piped back over
  SSH or written via `--out-dir`.
- ✅ **Deterministic code first**: planning, waste optimization, and list building are plain code.
  LLM/agent use is minimal, isolated, and only where code clearly can't do the job.

## Non-goals
- ✅ v1 excludes: frequency/day-of-week/per-person/substitution/combination diet rules; nutrition.
- 💭 Future maybe: calories & macros, ideally via an existing tool/data source, not built here.
- ✅ No web/mobile UI for now; **likely later**, exposing the same plan tweaks (design for it).
