---
id: task-001
title: "Scaffold the Python project, make tools/check real, pin CookCLI"
---

# task-001: Scaffold the Python project, make tools/check real, pin CookCLI

## Summary
Creates the `meals` Python package with a stub CLI, replaces the failing `tools/check` stub
with the real merge gate, and installs a pinned CookCLI whose JSON output is locked down by
contract tests. Later milestones build on CookCLI's JSON, so its shapes are recorded here
before any code depends on them.

## Must Have
- [ ] `uv run meals --help` and `uv run meals --version` exit 0; `--version` prints the
      package version.
- [ ] `tools/check` runs, through `uv`, `ruff format --check`, `ruff check`, `mypy` with
      `strict = true`, and `pytest`, and meets every rule in `.claude/docs/pipeline.md`
      § Checks (any working directory, exit 0 only when all ran and passed, missing tool
      fails, `--smoke` accepted, `--offline` accepted).
- [ ] A repo script installs the pinned CookCLI release into a gitignored directory inside the
      repo, verifies the download against a SHA-256 checksum committed in the repo, and fails
      with a clear message on a checksum mismatch or an unsupported platform.
- [ ] `tools/check` installs the pinned CookCLI when it is missing; with `--offline` and no
      installed binary, it fails with a message saying to run it once online.
- [ ] Contract tests run the pinned `cook` against fixture recipes and a fixture `.menu`, and
      fail if the JSON fields that `docs/design.md` relies on are missing or change type:
      parsed recipe metadata (`servings`, `time`, `tags`), per-ingredient name, quantity and
      unit, scaled quantities, and the shopping list for a `.menu` grouped by `aisle.conf`
      section with `pantry.conf` items removed.
- [ ] `.claude/docs/cookcli-contract.md` records the observed JSON shapes and the pinned
      version, and answers `docs/design.md` § 10 items that concern CookCLI; `docs/design.md`
      § 10 points to it for those items instead of listing them.
- [ ] `.gitignore` covers the virtual environment, uv, mypy, ruff and pytest caches, and the
      CookCLI install directory.

## Decisions
- Python 3.11 or later: the code reads TOML with stdlib `tomllib`.
- `uv` manages the toolchain and dependencies, and `tools/check` calls it, so the gate needs no
  setup step (pipeline contract).
- mypy `strict = true` is the static checker; ruff lints and checks formatting; pytest runs
  tests (`CLAUDE.md` § Project conventions).
- Pin one CookCLI release and verify a committed checksum: the tool depends on its JSON shapes,
  and an unpinned upgrade could change list output silently.
- The CookCLI installer is Python, not shell: it does HTTP and checksum work
  (`CLAUDE.md` § Standing task-planning obligations, "Scripts stay simple").
- Target platform is Linux, where the tool runs (on the user's server). Support x86_64 and
  aarch64; any other platform is a clear error.
- No product features in this task: `meals init` and `store.py` stay in `docs/roadmap.md` M0.

## Notes
- Pick the latest stable CookCLI release from github.com/cooklang/cookcli at implementation
  time; record the version and checksums next to the installer, as the only home of those
  values.
- Check early which `cook` subcommands and flags emit JSON (`cook recipe`, `cook
  shopping-list`) and whether `shopping-list` accepts a `.menu` file with scaled recipe
  references; the answer shapes M2. If it does not, record that in the contract doc and tell
  the user before finishing, since `docs/design.md` § 7 assumes it.
- Contract fixtures: a few `.cook` recipes using quantities, units, a multi-word ingredient,
  metadata (`servings`, `time`, `tags` including `batch`), plus an `aisle.conf`, a
  `pantry.conf`, and a `.menu` that scales one recipe. Keep them under `tests/fixtures/`.
- Unit-test the installer's checksum and platform logic with fakes; only the contract tests
  run the real binary (`CLAUDE.md` § Standing task-planning obligations, "Test where the risk
  is").
- Suggested layout: `src/meals/` package with a `meals` console script in `pyproject.toml`.

## Checklist
- [x] Probe CookCLI's JSON, menus, pantry and server URLs
- [x] Fixture data directory and contract tests
- [x] Package, stub CLI and tool configuration
- [x] CookCLI installer with tests
- [x] `tools/check` with tests
- [x] Contract doc, `docs/design.md` § 10

## Review log

### Round 1: REJECTED
- **F1: Contract doc wrongly says `cook recipe` fails on a missing recipe reference** (`.claude/docs/cookcli-contract.md:13`): only `shopping-list` exits 1; `cook recipe` exits 0 silently and returns the reference as an ingredient. Blocks because the doc must record observed behavior, and an import validator built from its advice would accept a dangling reference.
- **N1: `cook server` section omits the host-name restriction** (`.claude/docs/cookcli-contract.md:72`): with `--host` alone, a request by host name gets a 403; it also needs `--cors-origin`.
- **N2: `design.md` § 2 still describes a `[staples]` section** (`docs/design.md`): staples are a top-level list, and the same list under a `[staples]` header is rejected.
- **N3: The gate test cannot notice a missing `uv sync` step** (`tests/test_check.py:12`): `"sync"` also matches `--no-sync`; use `"sync --locked"`.
- **N4: Category order is documented but not pinned** (`tests/test_cookcli_contract.py:91`): the test compares dicts, which ignore order.

### Round 2: APPROVED
- **N1: The validation advice misses an unclosed brace** (`.claude/docs/cookcli-contract.md:17`): `Use @rice{1%kg` passes `cook recipe` and `cook shopping-list` with no warning and gives `rice` a null quantity; with a later ingredient on the line, that ingredient disappears into the unit. The import validator (`docs/design.md` § 8 step 4) must check for stray braces itself.

### Round 3: REJECTED
- **F1: The docs reject `cook doctor validate` without accounting for its `--strict` flag** (`.claude/docs/cookcli-contract.md:17`, `docs/decisions.md:206`, `docs/roadmap.md:28`, `docs/design.md:174`): with `--strict` it exits 1 on parse errors, dangling references, ignored front matter and unsupported `servings`. Blocks because D19 logs a wrong reason for replacing it, and the docs lead to code one flag makes unnecessary ("Reuse before building"). Our own checks are still needed for what `--strict` misses.
- **N1: "No warning from any `cook` command" is false for missing `servings`** (`.claude/docs/cookcli-contract.md:24`): `cook shopping-list` warns on a menu that scales such a recipe.
- **N2: The architecture diagram still lists `doctor` among the `cook` calls** (`docs/design.md:12`): settle together with F1.
- **N3: One rewritten bullet is not wrapped** (`docs/requirements.md:167`).

### Round 4: APPROVED
- **N1: One rewritten line is not wrapped** (`docs/design.md:176`).
- **N2: `--strict` does not catch a menu reference that cannot be scaled** (`.claude/docs/cookcli-contract.md:17`): it exits 0 on a menu that scales a recipe without `servings`, and on `{8 servings}`. Only `cook shopping-list` warns, and the recipe's name replaces its ingredients on the list.
