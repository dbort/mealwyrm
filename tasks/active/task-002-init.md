---
id: task-002
title: "Create the data directory with meals init"
---

# task-002: Create the data directory with meals init

## Summary
Adds `meals init <dir>`, which sets up the folder for recipes, config and menus with commented
starter files and remembers where it is for later commands. It also removes the planned hidden
git history from the docs, because the user dropped that feature. This finishes milestone M0.

## Must Have

Creating the directory:
- [ ] `meals init <dir>` creates the layout in `docs/design.md` § 2 as plain files, prints the
      absolute path, and exits 0. `<dir>` may be missing (parents are created) or an existing
      empty directory.
- [ ] If `<dir>` is a file or a directory with any content, hidden files included, init exits
      nonzero with an error naming it and changes nothing.
- [ ] If init fails at any point, it exits nonzero with a clear message, and `<dir>` and the
      recorded location are as they were, so the same command can be rerun.

Starter files:
- [ ] `meals.toml`, `packages.toml`, `aisle.conf` and `pantry.conf` have short comments that
      explain their format. `aisle.conf` has a starter set of store sections with common
      ingredients, and `pantry.conf` has a few common staples, including salt, black pepper,
      olive oil and water.
- [ ] Every setting in `meals.toml` is commented out. The file parses as TOML as created and
      also with every setting uncommented.
- [ ] A test runs the pinned `cook` on a directory made by init, plus one recipe: the shopping
      list omits a starter staple, puts a starter ingredient in its section, and CookCLI prints
      no warning.

Finding the directory:
- [ ] Init records the absolute path in a TOML file under `$XDG_CONFIG_HOME/meals/`, or
      `~/.config/meals/` when that variable is unset or empty.
- [ ] If a different directory is already recorded and still exists, init exits nonzero, names
      that directory and the file that records it, and changes nothing. If the recorded
      directory is gone, init proceeds and records the new one.
- [ ] One function returns the data directory for later commands: `$MEALS_HOME` when set and not
      empty, otherwise the recorded path. Each of these is a distinct clear error: neither is
      set (it says to run `meals init`), the chosen path is not a directory, and the recording
      file is malformed.
- [ ] When `$MEALS_HOME` is set to a different directory, init still succeeds and prints that
      later commands will use `$MEALS_HOME` instead of the new directory.

Docs:
- [ ] `docs/design.md` § 2 states how the data directory is found (`$MEALS_HOME`, then the path
      recorded by init), and § 4 lists `meals init <dir>`.
- [ ] No doc says that `meals` runs git or keeps a history of the data directory, except past
      entries in `docs/decisions.md`. A new entry there records the decision to drop it, its
      reasons, and that it replaces the git parts of D3, D6 and D16.

## Decisions
- Init records the location and `$MEALS_HOME` overrides it: `ssh server meals plan` often does
  not load the shell profile, so a variable alone would be missing there.
- Refuse a non-empty directory instead of filling in missing files: the simplest rule, and it can
  never overwrite recipes or config.
- Refuse a second init while the recorded directory exists: silently switching would hide the
  user's real recipes.
- Starter files are commented templates with a starter set of aisles and staples. Settings are
  commented out so that defaults stay in code.
- No git in the data directory; `meals` never runs git (user, 2026-12-14). Git was chosen to sync
  recipes between machines, and D16 removed that need by keeping everything on one server. No
  planned feature reads the history, and it sits on the same disk as the data, so it is a weak
  backup. Backing up is left to the server; a user can still run `git init` there themselves.
- `<dir>` is required: a default location would be one more rule to document.
- No other subcommand, no `config.py` and no validation of the config files: M1 owns those.

## Notes
- Files that mention the dropped history: `docs/requirements.md` (Recipe collection, Scope, UX
  principles, Deployment & storage), `docs/design.md` (§ 1 diagram, § 2 layout, § 3 `store.py` row
  and external binaries, § 7 step 4, § 8 step 6), `CLAUDE.md` (§ Project conventions: `git` under
  External tools, and the "Storage" convention). "History" meaning past `.menu` files stays, and
  so does the `git rebase -i` comparison. Git remains in use for developing this repo.
- `docs/requirements.md` also mentions a possible laptop-side CLI that syncs through hidden git;
  drop the mechanism and keep the idea.
- Building the directory under a temporary sibling name and renaming it into place makes the
  all-or-nothing rule simple. Renaming onto an existing empty directory works on Linux. Record
  the location last, and undo the rename if recording fails.
- `aisle.conf` comments start with `//`. A `#` line is read as an ingredient. The `pantry.conf`
  staples format is in `.claude/docs/cookcli-contract.md` § `config/pantry.conf`. Add the
  `aisle.conf` comment rule to that doc.
- Ship the templates as package data so an installed `meals` finds them.
- The setting names and values come from `docs/design.md` § 2. `docs/roadmap.md` M1 requires a
  test that the template matches the defaults in code once those exist.
- `meals` with no subcommand prints help and exits 0 today; keep that.
- Tests set `HOME`, `XDG_CONFIG_HOME` and `MEALS_HOME` so they never touch the real ones.

## Checklist

## Review log
