# Decision Log

Each entry: question → answer → rationale/implications. Newest at the bottom.

## D0: Initial brief (2026-12-13)
- Weekly dinners for N people, shopping list, minimize waste via package-size-aware recipe
  selection, local growing recipe set, easy recipe entry. Personal use.

## D1: Form factor (2026-12-13)
- **Q:** CLI / web app / chat agent / hybrid?
- **A:** CLI on a laptop. Weekly output gets pasted into the user's **Obsidian vault**.
  Prefer **as much as possible done by deterministic code**, not agents.
- **Implications:** Output should be Obsidian-friendly Markdown (copy-paste ready, maybe
  written straight to a file). LLM use limited to places code can't do well (e.g. parsing
  free-text recipes), and should be optional or isolated. Web/phone UI is out of scope for now.

## D2: Recipe storage, part 1 (2026-12-13), partial, tradeoffs under discussion
- **Q:** Recipes as Obsidian notes with YAML frontmatter / separate git repo / SQLite?
- **A:**
  - YAML frontmatter conflicts with how the user normally uses Obsidian. Not a fan.
  - User does **not** want to hand-write files in a strict format.
  - **Ingestion = agent's job**: give it a URL, PDF or pasted text; it converts to the common
    format. **Code validates** the result's syntax/schema. (This is the one sanctioned LLM role.)
  - Open to a vault, but a **dedicated recipes vault**, separate from the main vault,
    **synced via git**.
- **Still open:** where the structured data lives (frontmatter vs parseable body vs sidecar
  data file + generated view). Resolved in D3 and D4.

## D3: Recipe storage, part 2: drop Obsidian for the store (2026-12-13)
- **Q:** Parseable Markdown in a vault (B) vs canonical data files + generated views (C)?
- **A:** Forget Obsidian for the recipe store; it adds complexity. The store is **primarily
  for the tool/agent**, **secondarily human-readable**.
- **Supersedes** D2's "dedicated Obsidian vault". Still in git; still agent ingestion + code
  validation; still no hand-writing.
- **Assumed unchanged (D1):** the weekly plan/shopping list is still Markdown pasted into the
  main vault.

## D4: Format: evaluate TOML + existing standards (2026-12-13), ✅ DECIDED: Cooklang
- **A:** Adopt **Cooklang**. Guiding principle: **as little custom code / reinvention as
  possible**. Inline-only ingredients are fine: the ingredient list is cheaply derived by
  parsing `.cook` files (ms per run); could index into a DB later if ever needed.

## D5: Architecture & language (2026-12-13), ✅ DECIDED
- **A:** Lean on **CookCLI**: our planner writes a standard `.menu` file; CookCLI produces the
  shopping list (JSON), aisle grouping, pantry subtraction, and validation (`cook doctor`).
  Our code: planner, package rounding, Markdown rendering, ingestion glue.
- **Language: Python.** Uses `recipe-scrapers`, `tomllib`; planner reads per-recipe ingredient
  data via `cooklang-py` or CookCLI JSON (TBD during build).
- **Pin CookCLI version** and add a contract test that fails if its JSON output shape changes.

## D6: Package catalog & review UX (2026-12-13), ✅ DECIDED
- **Catalog:** `config/packages.toml` as proposed (package sizes, count/volume→weight
  conversions, keeps_days). Staples via Cooklang `pantry.conf`. Missing entry ⇒ "buy exact",
  no waste score. **One store / one set of package sizes.**
- **No git in the day-to-day UX.** Git (and storage/sync generally) is a hidden backend detail.
  Reviewing/approving agent-proposed data (new ingredients, catalog entries) happens **inside the
  tool's own UX** (e.g. a prompt during import), never via diffs/commits. Tool may auto-commit
  behind the scenes.
- **Correction loop:** if a suggested package size can't be bought, the user can correct it
  (give the sizes that are actually available); this updates the catalog and can **re-run the
  shopping list and/or re-plan** the week.
- **Q:** Proposed YAML-per-recipe. User asked to also evaluate TOML (fewer ambiguities) and look
  for existing standard formats.
- **Research:** `research-formats.md`. Findings: Cooklang is the only live, tooled standard;
  covers shopping lists/aisles/pantry/menus/scaling/validation but not package-size
  optimization. schema.org is useful only as an ingestion source (via `recipe-scrapers`).
  TOML is preferred over YAML for any data files we own.
- **Recommendation:** Cooklang for recipes; own TOML package catalog for waste data.

## D7: Weekly review UX: `$EDITOR`, rebase-style (2026-12-13), ✅ DECIDED (format TBD)
- **Q:** Interactive prompt loop (swap/lock/skip commands)?
- **A:** Too fiddly. Instead, like `git rebase -i`: tool **generates a plan file and opens
  `$EDITOR`**; user reorders / deletes / tags lines. **Be strict**: reject unexpected edits with
  a clear error rather than guessing intent.
- **Open at the time:** exact file grammar and iteration semantics (resolved in D8).

## D8: Plan-file grammar & loop (2026-12-13), ✅ ACCEPTED ("rough shape")
- Accepted proposal: 7 night lines in Mon→Sun order (line order = day; reordering moves dinners);
  verbs `keep`, `swap <recipe> [+tag]`, `skip`, `cook <recipe>`; header comments with waste
  estimate; editable `package <ingredient> <size>` lines.
- Loop: save → strict validate (on error, reopen editor with errors as comments) → if any
  swap/cook/package change, re-plan non-`keep` nights and reopen → save with no changes = accept
  (write `.menu` + Markdown, background save/sync) → empty file = abort.
- Defaults chosen by Claude, not explicitly confirmed (fine-tune during build): deleting a line is
  an error (use `skip`); lines are not day-labelled.
- **Future:** a web/mobile UI offering the same tweaks. ⇒ The plan-edit operations must live in a
  UI-independent core; the `$EDITOR` file is just the first front end.

## D9: Waste definition, carryover, perishables ordering (2026-12-13), ✅ DECIDED
- **Waste = leftover fraction of packages that will spoil** (option c): leftovers of items whose
  `keeps_days` outlasts a reasonable horizon are not waste. **Cost is irrelevant**; no prices.
- **Carryover: yes to start**, but user will *not* use the tool every week and in practice
  mentally skips items already in the pantry while reading the list. ⇒ carryover must be
  low-trust/self-expiring (stale entries shouldn't silently drop items from the list).
- **Perishables early in the week:** wanted (user cooks seafood early) but **only if cheap** in
  complexity. ⇒ candidate: simple post-plan sort by shortest `keeps_days`, respecting fixed nights.
- **New requirement (batch cooking):** option to cook a larger batch of some meals (stews, soups,
  curries) and eat leftovers on later nights. Details in D10.

## D10: Batch cooking, per-meal people, carryover display, perishable sort (2026-12-13), ✅ DECIDED
- Confirmed: carried-over items shown in a **"Probably have (left over from <date>)"** section of
  the list, not silently removed; entries past `keeps_days` drop out entirely.
- Confirmed: perishable ordering = simple post-plan sort by most-perishable ingredient, fixed
  nights don't move.
- Batch: recipes tagged `batch` in Cooklang metadata (import agent sets it; user can correct).
  **Planner proposes batches itself**, capped per week; **cap configurable** (default 1).
  User can add more manually.
- Leftovers default to the **next night**; user can reorder.
- Syntax: **ASCII `x2`** multiplier (not `×`).
- User may edit `x2`→`x3` and the tool adapts (scaling, list). **Not all portions need a
  `leftovers` line**; extras may be frozen; unconsumed batch portions are *not* waste.
  Strict check only: `leftovers` lines ≤ (multiplier − 1), each after its cook night, within the
  dish's keep window.
- **Per-meal people override** (company over): proposed token `p5` on a night line.
- Multiplier × people defines servings written to `.menu` (`{N%servings}`) → CookCLI scales.

## D11: Planning rules (2026-12-13), ✅ DECIDED
- ✅ Variety over time: no repeat of a recipe cooked in last N weeks (default 3), history from
  past `.menu` files.
- ❌ **No within-week ingredient/protein variety rule.** User often eats chicken nightly and is
  happy repeating a vegetable on consecutive days (good for waste). No `kind = protein` field.
- ✅ Weeknight max cook time (default 45 min) from Cooklang `time` metadata; unknown time allowed.
- ✅ Household-wide dietary exclusions in config.
- ✅ No default skip nights; planner fills 7, user marks `skip`.
- ✅ **New: recipe rating + feedback loop**, captured so rating-based decisions can be made later.
- **Process note:** don't capture the user's personal specifics now; design restrictions
  generically and ask about *categories* of restriction any user might need, esp. hard outliers.

## D12: Dietary restriction scope (2026-12-13), ✅ DECIDED
- Support only: (1) hard ingredient exclusions, (2) hard category exclusions via catalog
  `contains = [...]` tags (unknown ingredients fail closed when a category rule is active),
  (3) soft dislikes (planner penalty).
- Out of scope: frequency, day-of-week, per-person, substitutions, combination (kosher) rules.
- **Possible future:** calories/macros tracking (not v1). Prefer an existing tool/data source over
  building it (e.g. Cooklang `config/db/*/nutrition.yml` convention, or an external tracker).

## D13: Ratings & feedback capture (2026-12-13), ✅ DECIDED (as recommended)
- "Last time" section at top of the next plan file: `made <recipe> [1-5] [# note]` /
  `missed <recipe>`. Ratings optional; strict validation otherwise. Omitted if the last plan is
  stale (e.g. months old).
- Doubles as actual-cooked correction: `missed` ⇒ long-keeping ingredients → "probably have";
  perishables assumed spoiled.
- Ad-hoc: `mealwyrm rate <recipe> <1-5> ["note"]`.
- Storage: separate per-week TOML feedback log next to that week's `.menu`; recipe files stay
  content-only. Hidden backend storage.
- Planner use deferred (ideas: prefer high-rated, exclude ≤2, surface notes in output).
- Also implicitly accepted (no objection): `xN` = N × that night's people; leftovers lines consume
  their night's people count; error if over-consumed.

## D14: Weekly output note (2026-12-13), ✅ DECIDED
- **No Markdown tables** (hard to read as raw text / portrait mobile). Use bulleted lists.
- Output: **stdout** by default, plus a **CLI arg to write a dated file under a directory**
  (e.g. `--out-dir ~/vault/Meals` → `2026-12-14 Meals.md`).
- Contents: dinner list (names, people, batch/leftover/skip markers, short notes) + shopping
  list (aisle-grouped checkboxes, package to buy + needed amount, "Probably have" section,
  expected leftovers). **No recipe steps** in the note for now.
- **New need:** an easy way to **view recipes while cooking** (resolved in D15).

## D15: Cooking view (2026-12-13), ✅ DECIDED
- Use **CookCLI's `cook server`** (zero custom code). Scaling on the page is fine (no pre-scaled
  per-night exports in v1).
- User will likely run `cook server` on their **Linux server** (always on), not the laptop.
- ⇒ Weekly note links each dinner to the server URL (configurable base URL).
- ⇒ Recipes must be synced laptop → server (resolved in D16).

## D16: Deployment & sync (2026-12-13), ✅ DECIDED: B (server-only)
- Everything (CLI, data folder, `cook server`) runs on the user's **Linux server**; used over
  **SSH** (`ssh -t server mealwyrm plan` opens `$EDITOR` there).
- Single copy of data ⇒ **no sync logic**. Git is kept only as hidden history/backup
  (auto-commit after mutating commands).
- Getting the note to the laptop/vault: pipe stdout over SSH, or `--out-dir` pointing at a
  server-side folder that's synced elsewhere. Option A (laptop CLI + hidden git push) remains a
  possible later upgrade.

## D17: Ingestion sources & LLM access (2026-12-13), sources ✅, LLM backend PROPOSED
- ✅ Sources: URL (recipe-scrapers first, page-text fallback), photo of cookbook page, PDF,
  pasted text (stdin). Flow: extract → one LLM call → `cook doctor validate` + catalog check
  (one retry with errors) → review in `$EDITOR` (recipe + proposed catalog entries) → commit.
- User has a **Claude Pro subscription, no API account** ⇒ no Anthropic SDK/API key.
- Research (support.claude.com, code.claude.com, 2026-12-13): Pro includes Claude Code;
  `claude -p` (non-interactive) works when logged in with the plan and draws from
  **subscription usage limits** (an announced June 2026 change to Agent SDK/`claude -p` billing
  is currently paused per the support article). `--bare` mode does NOT use subscription login;
  avoid it.
- Proposal: LLM step = **pluggable shell command** (config `llm_command`), default
  `claude -p --output-format json` run on the server (one-time `claude` login there). Fallback
  **manual mode**: tool prints the prompt, user pastes it into claude.ai, pastes reply back.
- **✅ Confirmed (2026-12-13):** pluggable `llm_command` defaulting to `claude -p
  --output-format json` (Pro login on server, no `--bare`) + `--manual` copy/paste fallback.
  Verify during build that `claude -p` can read image/PDF files with a narrowly-allowed Read tool.

## D18: Recipe metadata & v1 scope (2026-12-13), ✅ DECIDED
- Metadata: Cooklang canonical keys only: `title`, `servings` (required), `time`,
  `source.url`, `tags` (incl. `batch`; used by `swap +tag`), optional `cuisine`/`course`/
  `difficulty`. Ratings and "last cooked" derived from feedback logs / past `.menu`s, never stored
  in recipes.
- v1 scope as proposed (layout+config+pinned CookCLI; import; plan; shopping list; note output;
  rate/check/auto-commit).
- **Change:** **bulk import is a fast-follow, needed before real use** (to seed the recipe DB).
  Scheduled immediately after single import in the build order.
- Later: ratings in planning, web/mobile UI, laptop sync, nutrition.
- Never: cost tracking, breakfast/lunch, multi-user, per-person/frequency/day-of-week diet rules.
- Requirements interview complete; architecture in `design.md`, milestones in `roadmap.md`.

## D19: CookCLI does less than assumed (2026-12-14)
- **Found** while pinning CookCLI (task-001): it never converts units, and `cook doctor validate`
  misses several mistakes that corrupt amounts, such as an unclosed brace. Details:
  `.claude/docs/cookcli-contract.md`.
- **Implications:** our code converts units, and a recipe validator shared by `mealwyrm check` and
  import adds checks for those mistakes to `cook doctor validate --strict`. This extends the
  validation in D5 and D17.

## D20: The project is named mealwyrm (2026-12-14)
- Renamed from `meals` before any data directory existed, so nothing needs migrating. The command,
  Python package, config file, environment variable and config folder all use the new name.
- Entries above use the new name throughout. Completed task files and older commits keep `meals`.

## D21: Instance, recipe roots and store folder (2026-12-14)
- **Replaces** the single data folder in D16. Everything still runs on the server.
- **Decision:** an instance holds one household's or account's settings, menus and ratings. Recipes
  live in named recipe roots outside it. Package sizes and aisles live in a store folder, which is
  inside the instance unless it is shared. Layout and rules: `design.md` § 2.
- **Why:** the three have different owners. Several accounts can cook from the same recipes, and a
  root may be someone else's repository, so `mealwyrm` writes only imported recipes there. Package
  sizes and aisles depend on where people shop, not on who they are.
- **One store folder per instance, no overrides:** there is one place to correct a wrong size.
- **Roots have names** because menus store them: a folder can then move without breaking old menus.
- **A recorded default instance**, rather than only an environment variable: `ssh server mealwyrm
  plan` often does not load the shell profile.
- **`mealwyrm init` refuses a directory with content** instead of filling in missing files: the
  rule is simple and can never overwrite anything.

## D22: No git in the data (2026-12-14)
- **Replaces** the git parts of D3, D6 and D16: `mealwyrm` never runs git and keeps no history of
  the data.
- **Why:** git was chosen to sync recipes between machines, and D16 removed that need by keeping
  everything on one server. No planned feature reads the history, and it would sit on the same disk
  as the data, so it is a weak backup.
- **Implications:** backup is left to the server. A recipe root may be a git repository, which the
  user manages. Commands must not overwrite data silently, because no history can restore it.
