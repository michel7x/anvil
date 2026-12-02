# 0008. Compose context from facet packs with a context model compiler, for Python projects only

- Status: Accepted
- Date: 2026-11-25

## Context

ADR 0004 left the template format and engine undecided. `src/anvil/templates/` is empty. Python projects differ along several independent axes: project kind, framework, datastore, ORM, toolchain, and target agents. A blueprint per combination duplicates shared knowledge (for example, REST API conventions) and grows combinatorially. ADR 0005 also requires that one canonical context serves every supported agent, with per-tool files generated so that they never drift.

ADR 0005 described blueprints as "Python first". The scope is now narrower: Anvil targets Python projects only.

## Decision

We will build Anvil as a compiler over **facets**. The full design is in [the facets proposal](../plans/facets-context-compiler.md).

- Each facet (for example `framework/fastapi`, `datastore/mongodb`, `orm/beanie`, `packaging/uv`, `agent/claude`) is a built-in **knowledge pack**: a `pack.toml` with typed records and Markdown bodies, shipped as package data under `src/anvil/packs/`.
- A frontend builds a project spec from CLI flags (`anvil new`) or from file-based detection in an existing repository (`anvil init`).
- Packs contribute records to one in-memory context model. Explicit merge policies (`append`, `override`, `unique`) resolve conflicts, and `requires`/`conflicts` are checked first.
- Per-agent **emitters** (AGENTS.md, Claude Code, Copilot) compile the model to files. Only emitters know agent file formats.
- We use no template engine. Conditions are data (`when`), substitution uses stdlib `string.Template`, and TOML is read with stdlib `tomllib`.
- Anvil supports **Python projects only**. The toolchain (packaging, lint, type-check, test) is a facet axis. uv, ruff, mypy, and pytest are Anvil's own tooling, not requirements for forged projects.

v1 scope: CLI flags as the only spec input, `anvil init` included, built-in packs only. The default toolchain is uv, ruff, mypy, and pytest. The v1 pack set is the minimum needed for the two reference projects ([decision 8](../plans/facets-context-compiler.md#decisions-from-review)).

This settles the engine question from ADR 0004 and narrows ADR 0005's "Python first" to "Python only".

## Alternatives considered

- **Layered template overlays** (each facet a template tree merged into text slots, as in copier or Yeoman): faster to start, but agent formats leak into every facet. Conflicts are resolved only by text order.
- **One blueprint per stack combination**: duplicates shared knowledge and does not scale.
- **Jinja2 as the template engine**: not needed once conditions are data. It would add a runtime dependency.
- **Multi-language support**: adds language, runtime, and toolchain axes before the Python design is proven.

## Consequences

- One source of truth for context. Adding an agent means adding one emitter.
- No new runtime dependency.
- The context model schema needs a version, because changes ripple through every pack and emitter.
- Pack authors write records and Markdown bodies, not finished files, so a `--dry-run` preview is needed.
- More toolchain axes mean more combinations. A test matrix of representative specs is needed.
- Follow-up after acceptance: update `docs/architecture.md` (components, data flow), replace `src/anvil/templates/` with `src/anvil/packs/`, and add the `init`, `check`, and `sync` commands.
