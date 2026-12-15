---
id: task-002
title: "Create an instance with meals init, separate from recipes and store data"
---

# task-002: Create an instance with meals init, separate from recipes and store data

## Summary
Adds `meals init <dir>`, which creates an instance: one household's or account's config, menus and
ratings, with commented starter files. Recipes live in separate folders, and package sizes and
store aisles in another, so several instances can share both. The task also updates the docs for
that split and removes the planned hidden git history, which the user dropped. This finishes milestone M0.

## Must Have

Creating an instance:
- [ ] `meals init <dir>` creates `config/`, `menus/`, `feedback/`, `staging/` and `recipes/` as
      plain files and folders, prints the absolute path, and exits 0. `<dir>` may be missing
      (parents are created) or an existing empty directory.
- [ ] Without `--store`, init also creates a store folder, `store/` inside the instance, with
      starter `packages.toml` and `aisle.conf`.
- [ ] `meals init <dir> --store <store dir>` uses an existing store folder: it records the
      absolute path as `store` in the new `meals.toml`, creates no `store/`, and leaves the store
      folder unchanged. If that folder lacks `packages.toml` or `aisle.conf`, init exits nonzero,
      names what is missing, and changes nothing.
- [ ] `--recipes <name>=<folder>`, which may be repeated, sets up recipe roots: the new `meals.toml`
      lists each under `[recipe_roots]` with its absolute path, sets `import_root` to the first one
      given, and `recipes/<name>` links to each folder. The folders are left unchanged. Without the
      option, init succeeds and prints how to add roots in `meals.toml`.
- [ ] Each of these `--recipes` mistakes exits nonzero with its own clear error and changes
      nothing: no `=`, a name with characters other than letters, digits, `-` and `_`, a repeated
      name, a path that is not a readable folder, and two folders that are the same or nested.
- [ ] Init expands a leading `~` in the `--store` and `--recipes` paths.
- [ ] `config/aisle.conf` is a link to the store's `aisle.conf` in both cases.
- [ ] If `<dir>` is a file or a directory with any content, hidden files included, init exits
      nonzero with an error naming it and changes nothing.
- [ ] If init fails at any point, it exits nonzero with a clear message, and `<dir>` and the
      recorded default are as they were, so the same command can be rerun.

Starter files:
- [ ] `meals.toml`, `packages.toml`, `aisle.conf` and `pantry.conf` have short comments that
      explain their format. `aisle.conf` has a starter set of store sections with common
      ingredients, and `pantry.conf` has a few common staples, including salt, black pepper,
      olive oil and water.
- [ ] Every setting in `meals.toml` is commented out, except those that `--store` and
      `--recipes` set. The file parses as TOML as created and
      also with every setting uncommented. It includes a commented example of `[recipe_roots]`
      with two named folders, of `import_root` and of `store`.
- [ ] A test runs the pinned `cook` on an instance made by init, with `--recipes family=<folder>`:
      the shopping list for a menu that names `./recipes/family/<recipe>` omits a starter staple,
      puts a starter ingredient in its section, and CookCLI prints no warning. The test covers a
      store made by init and one given with `--store`.

Finding the instance:
- [ ] The first init records the absolute path as the default instance, in a TOML file under
      `$XDG_CONFIG_HOME/meals/`, or `~/.config/meals/` when that variable is unset or empty.
- [ ] A later init creates its instance and leaves the default unchanged. It prints the default,
      the file that records it, and that `$MEALS_HOME` selects another instance. If the recorded
      default no longer exists, the new instance becomes the default and init says so.
- [ ] One function returns the instance for later commands: an explicitly passed directory, then
      `$MEALS_HOME` when set and not empty, then the recorded default. Each of these is a distinct
      clear error: none is set (it says to run `meals init`), the chosen directory does not exist,
      it is not an instance (no `config/meals.toml`), and the recording file is malformed.
- [ ] When `$MEALS_HOME` is set to a different directory, init still succeeds and prints that
      later commands will use `$MEALS_HOME` instead of the new instance.

Docs:
- [ ] `docs/design.md` describes instances, recipe roots and store folders as decided below: what
      each holds, how an instance is found, named roots, the links, recipe names, the import target
      and the `store` setting. § 4 lists `meals init <dir>` with its options and the planned
      `--home` and `import --to`.
- [ ] `docs/requirements.md` states the same split and no longer says that one data folder holds
      everything.
- [ ] `.claude/docs/cookcli-contract.md` records the CookCLI facts in Notes.
- [ ] No doc says that `meals` runs git or keeps a history of the data, except past entries in
      `docs/decisions.md`.
- [ ] `docs/decisions.md` gains an entry for the split into instance, recipe roots and store
      (replacing the single data folder in D16) and one for dropping git (replacing the git parts
      of D3, D6 and D16), with reasons.

## Decisions
- Data is split three ways (user, 2026-12-14). An instance holds settings, diet rules, staples,
  menus, ratings and import drafts. A store folder holds `packages.toml` and `aisle.conf`, which
  depend on where people shop and not on who they are. A recipe root holds only recipes, and
  `meals` writes nothing else there, caches included: roots may be someone else's repository, and
  several instances, possibly in different user accounts, share them.
- An instance lists its roots by name in `meals.toml` (`[recipe_roots]`, `family = "~/recipes"`).
  Subfolders are searched, so one root can be a folder that holds many cloned repositories. The
  name, not the path, appears in menus, so a folder can move without breaking them.
- An instance uses exactly one store folder, with no per-instance overrides: there is one place to
  correct a wrong size, and the correction reaches everyone. Someone who shops elsewhere uses
  another store folder. `store` in `meals.toml` names it; unset means `store/` in the instance, and
  a relative path is relative to the instance.
- `config/aisle.conf` is a link so that `cook server` and `cook doctor`, which look only there, see
  the shared aisles.
- `meals init` takes the recipe roots as options (user, 2026-12-14): otherwise every account would
  have to edit `meals.toml` before it could plan anything. The first root given becomes
  `import_root`, because it needs some default and the user controls the order.
- Root names are limited to letters, digits, `-` and `_`: they are folder names, TOML keys and part
  of CookCLI references.
- `meals` links each root at `recipes/<name>` in the instance, because CookCLI needs one tree.
- A recipe's full name is `<root>/<path in the root>`. Saved menus and feedback use it. The plan
  file uses the short file name while that is unique; an ambiguous short name is an error that
  lists the choices.
- `import_root` names the root that imports go to and `--to` overrides it; neither is needed with
  one root. Roots the user only follows are then never written to by accident.
- The first instance is the default, and `--home` or `$MEALS_HOME` selects another. The default is
  recorded in a file because `ssh server meals plan` often does not load the shell profile. Each
  user account has its own default.
- Refuse a non-empty directory instead of filling in missing files: the simplest rule, and it can
  never overwrite recipes or config.
- Starter files are commented templates with a starter set of aisles and staples. Settings are
  commented out so that defaults stay in code.
- No git in the data directory; `meals` never runs git (user, 2026-12-14). Git was chosen to sync
  recipes between machines, and D16 removed that need by keeping everything on one server. Recipe
  roots may be git repositories that the user manages; `meals` does not touch their git state. No
  planned feature reads the history, and it sits on the same disk as the data, so it is a weak
  backup. Backing up is left to the server; a user can still run `git init` there themselves.
- `<dir>` is required: a default location would be one more rule to document.
- No other subcommand, no `config.py` and no validation of the config files. Reading
  `[recipe_roots]` and `store`, keeping the links in step with them, resolving names and the
  `--home` option are M1.

## Notes
- Files that mention the dropped history: `docs/requirements.md` (Recipe collection, Scope, UX
  principles, Deployment & storage), `docs/design.md` (§ 1 diagram, § 2 layout, § 3 `store.py` row
  and external binaries, § 7 step 4, § 8 step 6), `CLAUDE.md` (§ Project conventions: `git` under
  External tools, and the "Storage" convention). "History" meaning past `.menu` files stays, and
  so does the `git rebase -i` comparison. Git remains in use for developing this repo.
- `docs/requirements.md` also mentions a possible laptop-side CLI that syncs through hidden git;
  drop the mechanism and keep the idea.
- Building the instance under a temporary sibling name and renaming it into place makes the
  all-or-nothing rule simple. Renaming onto an existing empty directory works on Linux. Record
  the location last, and undo the rename if recording fails.
- CookCLI 0.43.0 facts for the contract doc, tested with linked roots:
  - `cook shopping-list`, `cook doctor validate` and `cook server` follow links in the data
    directory, and same-named recipes in different roots stay distinct.
  - A menu reference by absolute path lists the path as an item, with exit status 0. One that
    leaves the data directory through `../` is not found.
  - In a recipe, `@./x` is relative to the data directory and `@../x` to the recipe's own file.
    A recipe that uses `@./x` for a neighbor in its own repository therefore works there and fails
    with "Recipe not found" through a link.
  - In a recipe, a `@../x` that leaves the data directory is dropped from the shopping list with
    its ingredients. The exit status is 0 and only a warning says so; `cook doctor validate
    --strict` exits 1.
  - A dangling link to a recipe folder is skipped without a warning.
  - A missing `config/aisle.conf`, a dangling link included, only warns, and every item lands in
    `other`. A missing file given with `--aisle` exits 1.
- Documents and code call the data directory an instance from here on, including `CLAUDE.md`
  (intro, § Project conventions, "Two repositories"). `tests/fixtures/data/` keeps its name.
- `aisle.conf` comments start with `//`. A `#` line is read as an ingredient. The `pantry.conf`
  staples format is in `.claude/docs/cookcli-contract.md` § `config/pantry.conf`. Add the
  `aisle.conf` comment rule to that doc.
- Files that place `packages.toml` or `aisle.conf` in `config/`: `docs/design.md` (§ 2, § 3
  `config.py` row) and `docs/requirements.md` (Recipe collection, Ingredient / package catalog,
  Deployment & storage).
- In `meals.toml`, `store` and `import_root` must come before the first table header, or TOML reads
  them as keys of that table.
- Not every shell expands `~` in `--recipes family=~/recipes`, so init does it.
- M1 reads `[recipe_roots]` from a hand-edited file and needs the same name and overlap checks, so
  put them in importable functions.
- Ship the templates as package data so an installed `meals` finds them.
- The setting names and values come from `docs/design.md` § 2, plus `[recipe_roots]`,
  `import_root` and `store`. `docs/roadmap.md` M1 requires a
  test that the template matches the defaults in code once those exist.
- `meals` with no subcommand prints help and exits 0 today; keep that.
- Tests set `HOME`, `XDG_CONFIG_HOME` and `MEALS_HOME` so they never touch the real ones.

## Checklist

## Review log
