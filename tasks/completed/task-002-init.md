---
id: task-002
title: "Create an instance with mealwyrm init, separate from recipes and store data"
---

# task-002: Create an instance with mealwyrm init, separate from recipes and store data

## Summary
Adds `mealwyrm init <dir>`, which creates an instance: one household's or account's config, menus and
ratings, with commented starter files. Recipes live in separate folders, and package sizes and
store aisles in another, so several instances can share both. The task also updates the docs for
that split and removes the planned hidden git history, which the user dropped. This finishes
milestone M0.

## Must Have

Creating an instance:
- [x] `mealwyrm init <dir>` creates `config/` (with `mealwyrm.toml` and `pantry.conf`), `menus/`,
      `feedback/` and `staging/`, prints the absolute path, and exits 0. `<dir>` may be missing
      (parents are created) or an existing empty directory.
- [x] Without `--store`, init also creates a store folder, `store/` inside the instance, with
      starter `packages.toml` and `aisle.conf`.
- [x] `mealwyrm init <dir> --store <store dir>` uses an existing store folder: it records the
      absolute path as `store` in the new `mealwyrm.toml`, creates no `store/`, and leaves the
      store folder unchanged. If `packages.toml` or `aisle.conf` is missing there or unreadable,
      init exits nonzero, names the file, and changes nothing.
- [x] `--recipes <name>=<folder>`, which may be repeated, sets up recipe roots: the new
      `mealwyrm.toml` lists each under `[recipe_roots]` with its absolute path, sets `import_root`
      to the first one given, and `recipes/<name>` in the instance is a link to each folder. The
      folders are left unchanged. Init prints which root imports will go to.
- [x] Without `--recipes`, init creates no `recipes/` and prints how to add roots in
      `mealwyrm.toml`. In no case does init create a place for recipe files inside the instance.
- [x] Each of these `--recipes` mistakes exits nonzero with its own clear error and changes
      nothing: no `=`, a name with characters other than letters, digits, `-` and `_`, a repeated
      name, a path that is not a readable folder, two folders that are the same or nested, and a
      folder that contains the new instance or is inside it.
- [x] Init expands a leading `~` in the `--store` and `--recipes` paths.
- [x] `config/aisle.conf` is a link to the store's `aisle.conf`, with or without `--store`. After an
      instance with its own `store/` is moved, the link still works.
- [x] If `<dir>` is a file or a directory with any content, hidden files included, init exits
      nonzero with an error naming it and changes nothing.
- [x] If init fails at any point, it exits nonzero with a clear message, and `<dir>` and the
      recorded default are as they were, so the same command can be rerun.

Starter files:
- [x] The files init creates (`mealwyrm.toml` and `pantry.conf`, plus `packages.toml` and
      `aisle.conf` when it creates the store) have short comments that explain their format.
      `aisle.conf` has a starter set of store sections with common ingredients, and `pantry.conf`
      has a few common staples, including salt, black pepper, olive oil and water.
- [x] Every setting in `mealwyrm.toml` is commented out, except those that `--store` and `--recipes`
      set. Each of `store`, `import_root` and `[recipe_roots]` that no option set appears as a
      commented example instead, with two named folders under `[recipe_roots]`. With any
      combination of options, the file parses as TOML as created and also with every setting
      uncommented.
- [x] A test runs the pinned `cook` on an instance made by init, with `--recipes family=<folder>`:
      the shopping list for a menu that names `./recipes/family/<recipe>` omits a starter staple,
      puts a starter ingredient in its section, and CookCLI prints no warning. The test covers a
      store made by init and one given with `--store`.

Finding the instance:
- [x] The first init records the absolute path as the default instance, in a TOML file under
      `$XDG_CONFIG_HOME/mealwyrm/`, or `~/.config/mealwyrm/` when that variable is unset or empty.
- [x] A later init creates its instance and leaves the default unchanged. It prints the default,
      the file that records it, and that `$MEALWYRM_HOME` selects another instance. If the recorded
      default no longer exists, the new instance becomes the default and init says so. If the
      recording file is malformed, init exits nonzero, names it, and changes nothing.
- [x] One function returns the instance for later commands: an explicitly passed directory, then
      `$MEALWYRM_HOME` when set and not empty, then the recorded default. Each of these is a
      distinct clear error: none is set (it says to run `mealwyrm init`), the chosen directory does
      not exist, it is not an instance (no `config/mealwyrm.toml`), and the recording file is
      malformed.
- [x] When `$MEALWYRM_HOME` is set to a different directory, init still succeeds and prints that
      later commands will use `$MEALWYRM_HOME` instead of the new instance.

Docs:
- [x] `docs/design.md` describes instances, recipe roots and store folders as decided below: what
      each holds, how an instance is found, named roots, the links, recipe names, the import target
      and the `store` setting. § 4 lists `mealwyrm init <dir>` with its options and the planned
      `--home` and `import --to`.
- [x] `docs/requirements.md` states the same split and no longer says that one data folder holds
      everything.
- [x] `.claude/docs/cookcli-contract.md` records the CookCLI facts in Notes.
- [x] No doc says that `mealwyrm` runs git or keeps a history of the data, except past entries in
      `docs/decisions.md`.
- [x] `docs/decisions.md` gains an entry for the split into instance, recipe roots and store
      (replacing the single data folder in D16) and one for dropping git (replacing the git parts
      of D3, D6 and D16), with reasons.

## Decisions
- Data is split three ways (user, 2026-12-14). An instance holds settings, diet rules, staples,
  menus, ratings and import drafts. A store folder holds `packages.toml` and `aisle.conf`, which
  depend on where people shop and not on who they are. A recipe root holds only recipes, and
  `mealwyrm` writes nothing else there, caches included: roots may be someone else's repository, and
  several instances, possibly in different user accounts, share them.
- An instance lists its roots by name in `mealwyrm.toml` (`[recipe_roots]`, `family = "~/recipes"`).
  Subfolders are searched, so one root can be a folder that holds many cloned repositories. The
  name, not the path, appears in menus, so a folder can move without breaking them.
- An instance uses exactly one store folder, with no per-instance overrides: there is one place to
  correct a wrong size, and the correction reaches everyone. Someone who shops elsewhere uses
  another store folder. `store` in `mealwyrm.toml` names it; unset means `store/` in the instance.
- Paths in `mealwyrm.toml` may start with `~`, and a relative path is relative to the instance.
- `config/aisle.conf` is a link so that `cook server` and `cook doctor`, which look only there, see
  the shared aisles.
- `mealwyrm init` takes the recipe roots as options (user, 2026-12-14): otherwise every account
  would have to edit `mealwyrm.toml` before it could plan anything. The first root given becomes
  `import_root`, because it needs some default and the user controls the order; init prints it so
  that a root the user only follows is not chosen unnoticed.
- Root names are limited to letters, digits, `-` and `_`: they are folder names, TOML keys and part
  of CookCLI references.
- `recipes/` in an instance holds only links that `mealwyrm` manages, one per root, and never recipe
  files. The links exist because CookCLI needs one tree. `recipes/` is absent while there are no
  roots.
- A recipe's full name is `<root>/<path in the root>`. Saved menus and feedback use it. The plan
  file uses the short file name while that is unique; an ambiguous short name is an error that
  lists the choices.
- `import_root` names the root that imports go to and `--to` overrides it; neither is needed with
  one root. Imports therefore never write to any other root.
- The first instance is the default, and `--home` or `$MEALWYRM_HOME` selects another. The default
  is recorded in a file because `ssh server mealwyrm plan` often does not load the shell profile.
  Each user account has its own default.
- Refuse a non-empty directory instead of filling in missing files: the simplest rule, and it can
  never overwrite recipes or config.
- Starter files are commented templates with a starter set of aisles and staples. Settings are
  commented out so that defaults stay in code.
- No git in the instance; `mealwyrm` never runs git (user, 2026-12-14). Git was chosen to sync
  recipes between machines, and D16 removed that need by keeping everything on one server. Recipe
  roots may be git repositories that the user manages; `mealwyrm` does not touch their git state. No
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
- Links into the instance's own `store/` must be relative, or they break when the temporary folder
  is renamed into place. Links to outside folders are absolute.
- A root that contains the instance would make a loop through `recipes/<name>`.
- CookCLI 0.43.0 facts for the contract doc, tested with linked roots. "Base directory" is the
  one `cook` runs in, or `--base-path`:
  - `cook shopping-list`, `cook doctor validate` and `cook server` follow links in the base
    directory, and same-named recipes in different roots stay distinct.
  - A menu reference by absolute path lists the path as an item, with exit status 0. One that
    leaves the base directory through `../` is not found.
  - In a recipe, `@./x` is relative to the base directory and `@../x` to the recipe's own file.
    A recipe that uses `@./x` for a neighbor in its own repository therefore works there and fails
    with "Recipe not found" through a link.
  - In a recipe, a `@../x` that leaves the base directory is dropped from the shopping list with
    its ingredients. The exit status is 0 and only a warning says so; `cook doctor validate
    --strict` exits 1.
  - A dangling link to a recipe folder is skipped without a warning.
  - A missing `config/aisle.conf`, a dangling link included, only warns, and every item lands in
    `other`. A missing file given with `--aisle` exits 1.
- Documents and code call the data directory an instance from here on, including `CLAUDE.md`
  (intro, § Project conventions, "Two repositories") and the contract doc. `tests/fixtures/data/`
  keeps its name.
- `aisle.conf` comments start with `//`. A `#` line is read as an ingredient. The `pantry.conf`
  staples format is in `.claude/docs/cookcli-contract.md` § `config/pantry.conf`. Add the
  `aisle.conf` comment rule to that doc.
- Files that place recipes in the data directory: `docs/design.md` (§ 2 layout, § 8 step 6),
  `docs/requirements.md` (Deployment & storage) and `CLAUDE.md` ("Two repositories").
- Files that place `packages.toml` or `aisle.conf` in `config/`: `docs/design.md` (§ 2, § 3
  `config.py` row) and `docs/requirements.md` (Recipe collection, Ingredient / package catalog,
  Deployment & storage).
- In `mealwyrm.toml`, `store` and `import_root` must come before the first table header, or TOML
  reads them as keys of that table.
- Not every shell expands `~` in `--recipes family=~/recipes`, so init does it.
- M1 reads `[recipe_roots]` from a hand-edited file and needs the same name and overlap checks, so
  put them in importable functions.
- Ship the templates as package data so an installed `mealwyrm` finds them.
- The setting names and values come from `docs/design.md` § 2, plus `[recipe_roots]`, `import_root`
  and `store`. `docs/roadmap.md` M1 requires a test that the template matches the defaults in code
  once those exist.
- `mealwyrm` with no subcommand prints help and exits 0 today; keep that.
- Tests set `HOME`, `XDG_CONFIG_HOME` and `MEALWYRM_HOME` so they never touch the real ones.
- 2026-12-14, deviation: init fills the directory in place and removes what it made on failure,
  instead of renaming a temporary sibling. Renaming over an existing empty directory strands a
  shell that is in it (`mealwyrm init .`), fails on a mount point, and needs a writable parent.

## Checklist
- [x] Instance lookup and default record (`instance.py`), root checks (`roots.py`)
- [x] Starter templates as package data
- [x] `mealwyrm init` (`init.py`, `cli.py`)
- [x] Tests, including the pinned `cook` on a created instance
- [x] Docs: design, requirements, decisions, CookCLI contract, `CLAUDE.md`

## Review log

### Round 1: REJECTED
- **F1: Rollback when a directory cannot be created is untested** (`src/mealwyrm/init.py:148`): the
  guard for a `mkdir` that fails before the instance exists can be replaced with `if True` and the
  suite passes; `_empty` would then raise `FileNotFoundError`, hiding "Permission denied" and
  skipping removal of parents already made. Add a test with an unwritable parent.
- **F2: Keeping the old default when recording fails is untested** (`src/mealwyrm/instance.py`,
  `write_default`): `partial = file` or dropping the `unlink` passes the suite. Add a test that
  makes the write or rename fail and asserts the old record is intact and no extra file remains.
- **F3: Recreating the recorded default is untested** (`src/mealwyrm/init.py:54`, `:73`): removing
  the `old_default == instance` handling passes the suite. Test it with the directory missing and
  with it empty, and assert the message.
- **F4: `mealwyrm` with no subcommand is untested** (`src/mealwyrm/cli.py`): disabling the branch
  passes the suite although the plain command would crash. Add a `main([])` test.
- **N1: A store folder that contains the new instance is accepted** (`src/mealwyrm/init.py:45`): init
  then adds the instance to the store folder, which the Must Have says is left unchanged.
- **N2: An inaccessible default counts as deleted** (`src/mealwyrm/init.py:55`): `os.path.exists` is
  also False on a permission error, so init would replace a default that still exists.

### Round 2: REJECTED
- **F1: Making a relative instance path absolute is untested** (`src/mealwyrm/instance.py:67`,
  `:79`): dropping `absolute_path` from `home_from_environment` or from `find_instance`'s explicit
  path passes the suite. `MEALWYRM_HOME=rel mealwyrm init rel` would then wrongly warn that later
  commands use another instance. The code is correct; add a test for both, and for no warning.
- **N1: The `NotADirectoryError` case of a deleted default is untested** (`src/mealwyrm/init.py:115`):
  parametrize `test_deleted_default_is_replaced`.
- **N2: Three error branches for unusual input are untested**: an unreadable `<dir>`
  (`src/mealwyrm/init.py:131`), an unreadable recording file (`src/mealwyrm/instance.py:32`) and a
  path that is not UTF-8 (`src/mealwyrm/paths.py:21`).

### Round 3: REJECTED
- **F1: Making a relative `--store` path absolute is untested** (`src/mealwyrm/init.py:41`,
  `tests/test_init.py:111`): every test passes an absolute or `~` path. Without `absolute_path`,
  `mealwyrm init meals --store shop` would exit 0, record `store = "shop"` and leave
  `config/aisle.conf` dangling, which CookCLI only warns about. The code is correct. Add a test that
  changes directory, passes `--store` and `--recipes` as relative paths, and asserts the absolute
  values in `mealwyrm.toml` and the link targets.
- **N1: Two parts of the "readable folder" check are not pinned** (`src/mealwyrm/roots.py:26`):
  dropping `not os.path.isdir(folder)` or `os.X_OK` passes the suite. Make the file in the test
  executable and add a mode 0o600 folder case.

### Round 4: APPROVED
- **N1: Cleanup after an interrupt is not pinned** (`src/mealwyrm/init.py:152`): changing `except
  BaseException` to `except Exception` in `_create` passes the suite. The code is correct; a
  `KeyboardInterrupt` case in `test_failure_midway_is_undone` would cover it.
- **N2: Quoting of the `--store` path is not pinned** (`src/mealwyrm/init.py`, `_settings`):
  replacing `toml_string(str(store))` with plain quotes passes the suite. A quote in the store
  folder's name in `test_given_store` would cover it.
