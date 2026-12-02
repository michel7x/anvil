# Facet-based context model compiler

- Status: Accepted. v1 is implemented: slice 1 (the core pipeline, the three emitters, `new`, `list`, and the Project 1 packs) and slice 2 (`init`, `check`, `sync`, and the Project 2 packs).
- Decision record: [ADR 0008](../adr/0008-facet-based-context-model-compiler.md)
- Date: 2026-11-25

## Purpose

Anvil must forge accurate agent context for many kinds of Python project. Projects differ along several independent axes: project kind, framework, datastore, ORM, toolchain, and target agents. A blueprint per combination would duplicate shared knowledge and grow combinatorially. This document proposes how Anvil composes context from small, independent **facets** instead.

Two options were reviewed:
- **A: layered template overlays.** Each facet is a template tree, merged by text slots.
- **B: context model compiler.** Each facet contributes typed data to one model, which per-agent emitters compile to files.

Option B was chosen, with the scope narrowed to **Python projects only**. This document describes B.

## Example

| | Project 1 | Project 2 |
|---|---|---|
| Kind | REST API | REST API |
| Framework | FastAPI | Flask |
| Datastore | MongoDB | MySQL |
| ORM / ODM | Beanie | SQLAlchemy |
| Toolchain | uv, ruff, mypy, pytest | poetry, ruff, pyright, pytest |
| Agents | Claude, Copilot | Claude, Copilot |

Both projects reuse the `python` base pack, `kind/rest-api`, `lint/ruff`, and `test/pytest`. Every other facet comes from a different pack.

## Decisions from review

1. **The toolchain is a facet axis.** uv, ruff, mypy, and pytest are Anvil's own tooling, not a requirement for forged projects.
2. **There is an ORM axis** (`orm/*`).
3. **Spec input in v1 is CLI flags only.** An `anvil.toml` file and interactive prompts are next steps.
4. **`anvil init`, which adopts an existing repository, is in v1.**
5. **No template engine.** Conditions on records are data (`when`). Variable substitution uses the stdlib `string.Template` (`$app_module`). Emitters build file structure in Python. TOML is read with the stdlib `tomllib`, and the model uses stdlib frozen dataclasses. No new runtime dependency is needed.
6. **Built-in packs only in v1**, shipped as package data. External packs come later.
7. **Default toolchain.** When the toolchain flags are omitted, `anvil new` uses `packaging/uv`, `lint/ruff`, `typecheck/mypy`, and `test/pytest`. `anvil init` uses detection instead, and falls back to the same defaults for any axis it cannot detect.
8. **v1 packs** are the minimum needed for Projects 1 and 2, 16 packs in all:
   - `python`
   - `packaging/uv`, `packaging/poetry`
   - `lint/ruff`
   - `typecheck/mypy`, `typecheck/pyright`
   - `test/pytest`
   - `kind/rest-api`
   - `framework/fastapi`, `framework/flask`
   - `datastore/mongodb`, `datastore/mysql`
   - `orm/beanie`, `orm/sqlalchemy`
   - `agent/claude`, `agent/copilot`

## Design

Anvil works like a compiler:

1. A **frontend** builds a `ProjectSpec` from CLI flags (`anvil new`) or from detection in an existing repository (`anvil init`).
2. The **resolver** checks the selected facets against each pack's `requires`, `requires_any`, and `conflicts` lists.
3. Each facet's **knowledge pack** contributes typed records to one in-memory `ContextModel`, the intermediate representation. Merge policies resolve conflicts.
4. **Emitters**, one per agent, compile the model into tool-specific files.

The model is the single source of truth. Packs never mention `.claude/` or `.github/`. Only emitters know agent file formats. Generation stays deterministic, with no LLM calls ([ADR 0005](../adr/0005-scaffolds-are-context-engineering-for-ai-agents.md)).

### Facet axes

| Axis | Examples | Notes |
|---|---|---|
| `python` | base, always on | Language conventions only: typing, `src/` layout, logging, pathlib, errors. |
| `packaging/*` | uv, poetry, pdm | Provides `$run` (`uv run`, `poetry run`) and the dependency commands. |
| `lint/*` | ruff, flake8+black | Lint and format commands, and lint rules. |
| `typecheck/*` | mypy, pyright, none | |
| `test/*` | pytest, unittest | Test commands and test rules (`tests/**`). |
| `kind/*` | rest-api, cli, library, worker | Kind-level conventions, such as endpoint design and contract tests. |
| `framework/*` | fastapi, flask, django, typer | `requires` a compatible kind. |
| `datastore/*` | mongodb, mysql, postgresql, sqlite, redis | |
| `orm/*` | sqlalchemy, beanie, django-orm, sqlmodel | `requires_any` compatible datastores: beanie needs mongodb, sqlalchemy needs a SQL store. |
| `agent/*` | claude, copilot | Each selects an emitter. Multi-valued. |

The examples outside the v1 pack set (decision 8), such as pdm, django, and postgresql, come after v1.

Commands compose across axes. `test/pytest` defines `test = "$run pytest"`, and `packaging/uv` sets `run = "uv run"`. The result is `uv run pytest` for Project 1 and `poetry run pytest` for Project 2.

### Package layout

```text
src/anvil/
  packs/                          # built-in package data (replaces templates/)
    python/pack.toml
    packaging/uv/pack.toml
    test/pytest/pack.toml
    kind/rest-api/pack.toml
    framework/fastapi/pack.toml
    datastore/mongodb/pack.toml
    orm/beanie/pack.toml
    <pack>/text/*.md              # prose bodies; $var substitution only
  model/
    spec.py        ProjectSpec: selected facets and variables
    context.py     ContextModel: Command, Convention, Rule (scope globs), Skill
                   (frozen dataclasses; Agent, McpServer, DocSection come later)
    packs.py       load and validate pack.toml (tomllib); registry by axis
    resolve.py     requires / requires_any / conflicts; one facet per single-valued axis
    merge.py       merge policies and `when` filtering
  frontends/
    flags.py       FacetChoices → ProjectSpec (CLI flags are the only input in v1)
    detect.py      FacetChoices detected in an existing repository, for `anvil init`
  emitters/
    base.py        Emitter protocol: emit(model) -> list[OutputFile]
    agents_md.py   AGENTS.md
    claude.py      CLAUDE.md, .claude/rules (paths:), skills, agents, settings
    copilot.py     .github/copilot-instructions.md, .github/instructions (applyTo:)
  pipeline.py      spec → resolve → merge → emit; write guards and writer
  specfile.py      render and read .anvil/spec.toml (facets and output hashes)
  drift.py         check and sync against the files on disk
```

Commands in `anvil.commands` stay thin and call `pipeline.py`, as [the architecture](../architecture.md) requires.

### Pack format

```toml
id = "orm/beanie"
requires_any = ["datastore/mongodb"]
conflicts = ["orm/sqlalchemy"]
detect = ["beanie"]                     # distribution names for `anvil init`

[[rule]]
id = "beanie-documents"
scope = ["src/**/models/**/*.py"]
body = "text/documents.md"

[[convention]]
text = "Define indexes in the Document Settings class, not ad hoc."
when = ["framework/fastapi"]            # only when FastAPI is also selected
```

```toml
id = "framework/fastapi"
requires = ["kind/rest-api"]
conflicts = ["framework/flask", "framework/django"]
detect = ["fastapi"]

[vars]
app_module = "app.main:app"

[[command]]
key = "run"                # unique key: one "run" command per project
run = "$run fastapi dev $app_module"
policy = "override"        # beats the generic placeholder from kind/rest-api
```

### Merge policies

| Policy | Meaning |
|---|---|
| `append` | Records accumulate, for example conventions and rules. This is the default. |
| `override` | A record replaces one with the same key from a pack of lower precedence. |
| `unique` | A second record with the same key is an error. |

Precedence follows the axis order: `python` < toolchain < `kind` < `framework` < `datastore` < `orm`. A conflict that no policy resolves raises an `AnvilError` subclass at build time.

### Detection (`anvil init`)

Detection reads files only. It never imports or runs project code.

Each pack declares its own markers, so detection has no per-tool code:

| Key | Matches | Example |
|---|---|---|
| `detect` | a dependency name (PEP 503 normalized) | `detect = ["fastapi"]` |
| `detect_files` | a repo-relative file | `detect_files = ["poetry.lock"]` |
| `detect_tools` | a `[tool.<name>]` section of `pyproject.toml` | `detect_tools = ["pyright"]` |

- **Dependencies** come from `pyproject.toml` only: `[project.dependencies]`, `[project.optional-dependencies]`, `[dependency-groups]`, and Poetry's dependency tables. Lockfiles are file markers only and are never parsed, because their transitive dependencies would cause false matches.
- **One axis, one match**: a single matching pack selects the facet. Several matches fail with an error that names the flag that settles it, such as `pass --typecheck`. No match leaves the axis unset, and the toolchain axes then use the defaults.
- **kind**: if it is not detected, it is taken from the detected framework's `requires`.
- **Agents** are not detected.
- Flags override every detected value. `init` prints the evidence (`framework/fastapi: dependency fastapi`) and the resolved facets, then writes. It refuses to overwrite existing files unless `--force` is given.

### CLI surface (v1)

```bash
# toolchain flags default to uv, ruff, mypy, pytest
anvil new NAME --kind rest-api --framework fastapi --db mongodb --orm beanie \
  --packaging uv --lint ruff --typecheck mypy --test pytest --agent claude --agent copilot
anvil init [PATH] [same flags, as overrides] [--force] [--dry-run]
anvil check [PATH]                    # exit 1 if any context file is missing, modified, or stale
anvil sync [PATH] [--force] [--dry-run]
anvil list                            # facets by axis
```

### Keeping context current

The forged project stores `.anvil/spec.toml`: the name, the resolved facets, the variables, and a `[files]` table with the sha256 of every other generated file.

- `anvil check` recompiles the spec with the installed packs and compares the result with the disk. It reports **missing**, **modified**, and **stale** files (stale: recorded in `[files]` but no longer generated). It is usable in CI and pre-commit.
- `anvil sync` writes missing files, and overwrites a file only if its content still matches its recorded hash. It removes stale files under the same rule. A file edited by hand, or one with no recorded hash, is a conflict. Sync then changes nothing and lists the files, unless `--force` is given. Files that Anvil never generated are never touched.

### Patterns

- **Pipeline / compiler**: frontend → intermediate representation → backends.
- **Plugin registry**: packs are discovered from package data. Emitters are selected by the `agent/*` facets.
- **Dependency order by axis**: `requires` and `requires_any` may only point at axes of lower precedence (checked when a pack loads), so precedence order is also a valid dependency order. No topological sort is needed.
- **Explicit merge policies**: conflicts fail at build time, not through text order.
- **Immutable value objects**: the core stays pure and testable without I/O or Typer.

## Trade-offs

Benefits:
- One source of truth. Agent formats live only in emitters, so adding an agent means adding one emitter.
- No new runtime dependency.
- Conflicts are explicit and caught early.

Costs:
- More upfront design. The model schema needs a version, because changes ripple through every pack and emitter.
- Authors write records plus Markdown bodies, not finished files. A `--dry-run` preview is needed.
- More toolchain axes mean more combinations. A test matrix of representative specs, starting with Projects 1 and 2, keeps this in check.

## Next steps

`anvil.toml` input, interactive prompts, and external packs (from a local directory or entry points) are out of scope for v1.
