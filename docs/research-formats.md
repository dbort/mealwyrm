# Research: Recipe Data Formats & Serialization (2026-12-13)

Question: is there an existing standard recipe format we can adopt instead of inventing one?
And if we roll our own, YAML or TOML?

## Candidates

### Cooklang (`.cook`): strong fit
- Plain-text markup: prose steps with inline ingredient annotations, e.g.
  `Add @canned tomatoes{400%g} and @cilantro{1/2%bunch}(chopped).`
  YAML front matter for metadata (`servings`, `time`, `tags`, `source`, ...).
- Active open-source ecosystem: spec + EBNF grammar + canonical test suite; reference Rust parser
  (`cooklang-rs`), community Python parser (`cooklang-py`, passes canonical tests), JS/WASM, Go.
- **CookCLI already does much of our non-novel work:**
  - `cook shopping-list` combines same-name ingredients across recipes or a `.menu` file.
  - `aisle.conf`: groups the list by store section, with `a|b` synonyms (doubles as an alias map).
  - `pantry.conf` (**TOML**): on-hand inventory by location, with `quantity`, `bought`, `expire`,
    `low`. Subtracted from shopping lists.
  - `.menu` files: meal plans (sections = days, references to recipes with scaling).
  - Scaling: `@./recipe{4%servings}`; `=` locks a quantity from scaling.
  - `cook doctor validate` (parse errors), `cook doctor aisle` (uncategorized ingredients).
  - JSON/YAML/Markdown output of a parsed recipe.
  - `config/db/<ingredient>/*.yml` free-form ingredient database (shown with store, price,
    package `quantity`); used by `cook report` templates.
- Publishes `llms.txt` guidance for LLMs generating Cooklang (helps the ingestion agent).
- **Gaps:** no notion of package sizes for optimization, no shelf-life durations
  (`expire` is a fixed date), no planner. That's exactly our novel part.
- **Risks/cons:** ingredients are embedded in prose (machine reads via parser, not directly);
  syntax gotchas (multi-word names need `{}`; `@? x` vs `@?x`); built mainly by one maintainer;
  extensions vs canonical spec differ; canonical naming relies on discipline (+ aisle synonyms).

### schema.org/Recipe (JSON-LD)
- The de facto *web publishing* format; `recipeIngredient` is an array of **free-text strings**
  ("3 apples"), so no structured qty/unit/name. An SEO format, not a storage format.
- **Useful as an ingestion source:** `recipe-scrapers` (Python, MIT, actively released) extracts
  recipes from schema markup/HTML for many sites + `wild_mode` for others. That makes URL
  import mostly **deterministic code**; the LLM is only needed to normalize ingredient strings
  (and for PDFs/free text).

### Open Recipe Format (ORF, YAML)
- YAML-based, professional-kitchen oriented. Docs last built Jan 2021; appears dormant, no
  meaningful tooling. Not worth adopting.

### RecipeML / REML / MealMaster (XML / legacy text)
- RecipeML: XML from 2000, v0.5, no active development. MealMaster: legacy archival format.
  Not candidates.

### Full apps (Mealie, Tandoor, Paprika)
- Server/GUI apps with their own DBs; don't fit "CLI + plain files in git". Not evaluated deeply.

## YAML vs TOML (for whatever data files we own)
| | YAML | TOML |
|---|---|---|
| Implicit typing gotchas | Yes: YAML 1.1 "Norway problem" (`NO` → false), `1.20` → float. Parser-dependent (1.1 vs 1.2). | Strings always quoted; explicit types. |
| Nested lists of records (ingredients) | Natural (`- {item: x, qty: 1}`) | `[[ingredients]]` blocks (verbose) or one-line inline tables |
| Long text (steps) | Block scalars | `"""` multi-line strings, fine |
| Python support | PyYAML / ruamel.yaml (third-party) | `tomllib` in stdlib (read-only); `tomli-w`/`tomlkit` to write |
| Comments | Yes | Yes |
| Agent writing it | Fine | Fine |

Assessment: for shallow, record-like files (ingredient/package catalog, config), **TOML is the
better fit**: less ambiguity, stdlib parser, and it matches Cooklang's own `pantry.conf`.
Schema validation would catch most YAML coercion errors anyway, so the gap matters less for
agent-written, validated files, but there's no reason to prefer YAML here.

## Sources
- https://cooklang.org/docs/spec/
- https://cooklang.org/docs/conventions/
- https://cooklang.org/docs/use-cases/shopping/ , https://cooklang.org/guides/pantry/
- https://github.com/cooklang/CookCLI
- https://cooklang.org/blog/45-recipe-reports-and-dashboards/ (ingredient db)
- https://cooklang.org/blog/44-cooklang-parser-integration-guide/ (parsers)
- https://pypi.org/project/cooklang-py/
- https://github.com/hhursev/recipe-scrapers
- https://developers.google.com/search/docs/appearance/structured-data/recipe
- https://openrecipeformat.readthedocs.io/
- https://en.wikipedia.org/wiki/RecipeML
- https://opensource.posit.co/blog/2026-05-21_in-defense-of-yaml/
