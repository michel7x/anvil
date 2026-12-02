# Architecture

Keep this document short and current. Agents read it before making structural changes.

## Purpose

Anvil is a CLI that forges **context-engineering scaffolds for AI coding agents**. From a set of facets, it generates the files that Claude Code, GitHub Copilot, and other agents read: shared rules, per-tool entry points, scoped rules, skills, custom agents, MCP and agent settings, and architecture/decision docs. Every project then starts agent-ready from the same proven baseline. Goals and non-goals are listed in `CLAUDE.md` (Project overview).

## Components

Anvil is a compiler over **facets** ([ADR 0008](adr/0008-facet-based-context-model-compiler.md), [design](plans/facets-context-compiler.md)). Everything except `cli` and `commands` is importable without Typer. File I/O is limited to pack loading, `frontends.detect`, `specfile.read`, `drift`, and the writer in `pipeline`.

| Module | Responsibility |
|--------|----------------|
| `anvil.cli` | Typer application: global options (`--verbose`), logging setup, command registration. |
| `anvil.commands.*` | One module per command (`new`, `init`, `check`, `sync`, `list`, `version`). `_options` holds the shared facet flags, and `_output` prints files for `--dry-run`. Each parses input, calls the core, renders output, and maps `AnvilError` to exit code 1. No business logic. |
| `anvil.frontends.flags` | `FacetChoices` (short names per axis, with `overlay` for flags over detection) and `spec_from_flags`, which maps them to facet ids and applies the default toolchain and agents. |
| `anvil.frontends.detect` | Reads an existing repository (`pyproject.toml` dependencies and tool sections, marker files) and matches each pack's `detect`, `detect_files`, and `detect_tools`. One match per axis, or a `DetectError`. |
| `anvil.model.spec` | Facet axes in precedence order, defaults, and `ProjectSpec`. |
| `anvil.model.packs` | Loads and validates `pack.toml` files into typed records. Each pack may only depend on axes of lower precedence. |
| `anvil.model.resolve` | Checks a spec against the registry (unknown facets, one facet per single-valued axis, `requires`, `requires_any`, `conflicts`) and returns the packs in precedence order. |
| `anvil.model.merge` | Merges the packs into a `ContextModel`: variables, `when` filtering, command policies (`unique`/`override`), and `$var` substitution with `string.Template`. |
| `anvil.model.context` | The agent-neutral context model (commands, conventions, rules, skills). |
| `anvil.emitters.*` | Compile the model into files: `agents_md` (always), `claude`, and `copilot` (selected by `agent/*` facets). |
| `anvil.pipeline` | `compile_spec` (resolve → merge → emit, then `.anvil/spec.toml`), the write guards `ensure_empty` (`new`) and `ensure_no_collisions` (`init`), and `write_outputs`. |
| `anvil.specfile` | Renders and reads `.anvil/spec.toml`: name, facets, variables, and the sha256 of every other output. |
| `anvil.drift` | `check` (missing, modified, stale files) and `plan_sync`/`apply_sync`, which overwrite or remove only files whose content still matches the recorded hash. |
| `anvil.packs` | Package data: built-in packs at `<axis>/<name>/pack.toml` with Markdown bodies in `text/`. The base pack `python/` is always applied. |
| `anvil.errors` | `AnvilError` and its subclasses `PackError`, `ResolveError`, `MergeError`, `TargetExistsError`, `DetectError`, `SpecFileError`, `SyncConflictError`. |
| `anvil.__main__` | `python -m anvil` entry point. Console script: `anvil = anvil.cli:app`. |

## Data flow

```text
anvil new NAME --kind … --framework …
  → frontends.flags.spec_from_flags      ProjectSpec (facet ids)
  → model.packs.load_registry            built-in packs, validated
  → model.resolve.resolve                packs in precedence order
  → model.merge.build_model              ContextModel
  → emitters (agents_md + agent/*)       list[OutputFile]
  → pipeline.ensure_empty + write_outputs   files under OUTPUT/NAME

anvil init PATH [flags]
  → frontends.detect.detect              FacetChoices + evidence
  → flags.overlay(detected)              flags win
  → spec_from_flags → compile_spec       (as above)
  → pipeline.ensure_no_collisions + write_outputs

anvil check PATH / anvil sync PATH
  → specfile.read                        ProjectSpec + recorded hashes
  → compile_spec                         expected files, with the installed packs
  → drift.check                          missing / modified / stale
  → drift.plan_sync → apply_sync         write, remove; conflicts need --force
```

Axis precedence, from lowest to highest: `python`, `packaging`, `lint`, `typecheck`, `test`, `kind`, `framework`, `datastore`, `orm`, `agent`. A later pack overrides an earlier one's variables, and may override its commands with `policy = "override"`.

## Exit codes

| Code | Meaning |
|------|---------|
| 0 | Success |
| 1 | Failure: an `AnvilError`, or `check` found drift |
| 2 | Usage error (Typer/Click) |

## External dependencies

- **Typer** (with Rich): CLI parsing and help rendering.

## Cross-cutting concerns

- **Logging**: stdlib `logging`, configured once in the `cli.main` callback. `--verbose` sets the level to DEBUG.
- **Output**: user-facing text goes through `typer.echo`. Errors go to stderr (`err=True`).
- **Errors**: core code raises `AnvilError` subclasses and never calls `sys.exit`.
- **Determinism**: the same spec and packs always produce the same files, in the same order, with LF line endings. No network, clock, or LLM.
