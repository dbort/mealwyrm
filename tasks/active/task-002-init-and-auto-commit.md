---
id: task-002
title: "Create the data directory with meals init and auto-commit changes to it"
---

# task-002: Create the data directory with meals init and auto-commit changes to it

## Summary
Adds `meals init <dir>`, which sets up the folder for recipes, config and menus with commented
starter files and remembers where it is. It also adds the hidden git history that every later
command uses to save its changes, including any edits made by hand since the last command.
This finishes milestone M0.

## Must Have

Creating the directory:
- [ ] `meals init <dir>` creates the layout in `docs/design.md` § 2 as a git repository with one
      commit and nothing uncommitted, prints the absolute path, and exits 0. `<dir>` may be
      missing (parents are created) or an existing empty directory.
- [ ] If `<dir>` is a file or a directory with any content, hidden files included, init exits
      nonzero with an error naming it and changes nothing.
- [ ] If init fails at any point, including git missing or the commit failing, it exits nonzero
      with a clear message, and `<dir>` and the recorded location are as they were, so the same
      command can be rerun.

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

Hidden history (`store.py`):
- [ ] Wrapping a command's changes produces up to two commits: first any changes already pending,
      as a separate commit labeled as manual edits, then the command's own changes, labeled with
      the command. Added, modified and deleted files are all included. With nothing to record,
      no commit is made.
- [ ] If the command's work raises, the exception propagates and no commit is made for its
      partial changes; the next wrapped command records them as pending.
- [ ] If committing fails, the command's work stays on disk, a one-line warning with the reason
      goes to stderr, and the command still succeeds. The next successful save includes the
      changes. Init is the exception (above).
- [ ] Commits work for a user with no git identity, and the user's git configuration does not
      affect them: tests cover a global ignore file that matches a recipe, required commit
      signing, and a failing global hook.
- [ ] If the data directory has no repository of its own but sits inside another one, saving
      warns and never commits to the outer repository.

Docs:
- [ ] `docs/design.md` § 2 states how the data directory is found (`$MEALS_HOME`, then the path
      recorded by init), and § 4 lists `meals init <dir>`.

## Decisions
- Init records the location and `$MEALS_HOME` overrides it: `ssh server meals plan` often does
  not load the shell profile, so a variable alone would be missing there.
- Refuse a non-empty directory instead of filling in missing files: the simplest rule, and it can
  never overwrite recipes or config.
- Refuse a second init while the recorded directory exists: silently switching would hide the
  user's real recipes.
- Starter files are commented templates with a starter set of aisles and staples. Settings are
  commented out so that defaults stay in code.
- Hand edits are committed separately, before the next command's changes: nothing is lost and the
  history stays readable.
- A failed commit warns and does not fail the command: the history is a backup, and a finished
  plan must not look failed because of it. The planner chose this default; the user was asked and
  gave no answer.
- `<dir>` is required: a default location would be one more rule to document.
- No other subcommand, no `config.py` and no validation of the config files: M1 owns those.

## Notes
- Only init calls `store.py` in this task, so tests call its functions directly.
- Pass `--git-dir` and `--work-tree` explicitly and drop inherited `GIT_*` variables. Otherwise
  git can walk up to an enclosing repository, or use one from the caller's environment.
- The global ignore file is the dangerous piece of user configuration: a match silently leaves a
  recipe out of the backup. Pointing `GIT_CONFIG_GLOBAL` and `GIT_CONFIG_SYSTEM` at `/dev/null`
  covers it together with signing and hooks, but check that git's default
  `$XDG_CONFIG_HOME/git/ignore` is also bypassed.
- Editor swap files should stay out of the history. `.git/info/exclude` does that without a
  visible file in the data directory.
- Building the directory under a temporary sibling name and renaming it into place makes the
  all-or-nothing rule simple. Renaming onto an existing empty directory works on Linux. Record
  the location last, and undo the rename if recording fails.
- Git does not track empty directories, so a restored copy lacks `staging/` and others. Later code
  must create a directory before writing to it; do not add `.gitkeep` files.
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
