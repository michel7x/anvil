# CLAUDE.md

The context for Claude Code working in this repository. This file is the **single source of truth** for project-wide rules.

## Project overview

Anvil is a command-line tool that forges **context-engineering scaffolds for AI coding agents**. A scaffold is the set of files that gives agents such as Claude Code and GitHub Copilot the context they need to work well in a project:
- shared rules (`AGENTS.md`) and tool entry points (`CLAUDE.md`, `.github/copilot-instructions.md`)
- path-scoped rules, Agent Skills, custom agents, MCP configuration, and agent settings/hooks
- the architecture and decision docs that agents read before making changes

**Goals**
1. **Agent-ready from day one**: a new application starts with complete, accurate context for AI agents.
2. **Multi-agent, single source of truth**: one canonical context serves every supported agent (Claude Code and GitHub Copilot first). Per-tool files are generated, not maintained by hand, so they never drift.
3. **Stack-aware**: Anvil targets **Python projects only**. It composes context from facets (kind, framework, datastore, ORM, toolchain, agents) that encode real commands and conventions. See `docs/adr/0008-facet-based-context-model-compiler.md` (Accepted). The uv/ruff/mypy/pytest rules below apply to Anvil itself, not to forged projects.
4. **Kept current**: forged projects include the tooling (sync script, `--check` in CI and pre-commit) that keeps the context consistent as the project evolves.

**Non-goals**
- Generating application code or business logic. The scaffold describes and guides the project; it doesn't implement it.
- Being an AI agent or calling LLMs. Anvil produces context files deterministically.

Current status: v1 works: `new`, `init`, `check`, `sync`, `list`, and `version`, with 16 built-in facet packs (FastAPI or Flask REST APIs on MongoDB/Beanie or MySQL/SQLAlchemy, with uv or Poetry, mypy or Pyright). Design: `docs/plans/facets-context-compiler.md`.

The context files in this repo (`CLAUDE.md`, `.claude/`) are Anvil's **own** development context, which is Claude-only except for source control, which GitHub Copilot owns (see [Git & pull requests](#git--pull-requests)). Anvil still forges scaffolds for other agents. These files are not templates, but they are the reference for the Claude output of the first (Python) blueprint. The reference files for other agents are preserved in git history (see `docs/adr/0006-claude-only-development-context.md`).

## Tech stack

- Python 3.14+ in a `src/` layout. The package lives at `src/anvil/`.
- [uv](https://docs.astral.sh/uv/) manages **everything** about the project: Python versions, virtualenvs, dependencies, the lockfile (`uv.lock`, always committed), and building (`uv_build` backend). See [uv only](#uv-only) below.
- [ruff](https://docs.astral.sh/ruff/) handles linting and formatting. [mypy](https://mypy.readthedocs.io/) runs in strict mode. [pytest](https://docs.pytest.org/) runs the tests.
- [Typer](https://typer.tiangolo.com/) is the CLI framework. It brings Rich in for help output.

## Commands

Run everything through `uv run` so the project environment is always used.

| Task | Command |
|------|---------|
| Install / sync deps | `uv sync` |
| Run the CLI | `uv run anvil --help` (or `uv run python -m anvil`) |
| Install CLI globally | `uv tool install .` |
| Tests | `uv run pytest` |
| Single test | `uv run pytest tests/test_cli.py::test_version_prints_version` |
| Coverage | `uv run pytest --cov=anvil --cov-report=term-missing` |
| Lint (autofix) | `uv run ruff check --fix .` |
| Format | `uv run ruff format .` |
| Type-check | `uv run mypy` |
| Lint container files | `docker run --rm -i hadolint/hadolint < containers/anvil.containerfile` |
| Add a dependency | `uv add <pkg>` (runtime) / `uv add --dev <pkg>` (dev) / `uv add --group <name> <pkg>` |
| Remove a dependency | `uv remove <pkg>` |
| Upgrade a dependency | `uv lock --upgrade-package <pkg> && uv sync` |
| Show dependency tree | `uv tree` |
| Install / pin Python | `uv python install` / `uv python pin 3.14` |
| Bump version | `uv version --bump patch` (or `minor` / `major`) |
| Build sdist + wheel | `uv build` |
| Build container image | `docker build -f containers/anvil.containerfile -t anvil .` (or `podman build`) |
| Run a one-off tool | `uvx <tool>` |

Before you call a task done, these must pass: `uv run ruff check . && uv run ruff format --check . && uv run mypy && uv run pytest`.

## uv only

All dependency, environment, settings, and build operations go through `uv`. No other tool is allowed for these jobs.

- **Dependencies**: use only `uv add`, `uv remove`, and `uv lock`. Never use `pip install`, `python -m pip`, `pipx`, `poetry`, `pipenv`, `conda`, or `requirements.txt` files.
- **Don't hand-edit** `[project.dependencies]`, `[dependency-groups]`, `[project.optional-dependencies]`, or `uv.lock`. Change them with `uv` commands. If you need a `requirements.txt` for some other system, generate it with `uv export`.
- **Version**: change it with `uv version`, not by editing `pyproject.toml`.
- **Python interpreter**: get it with `uv python install`. The `.python-version` file is managed by `uv python pin`.
- **Environment**: `.venv/` is created and updated only by `uv sync`. Run code with `uv run`, not by activating the venv or calling the system `python`.
- **Build and publish**: use `uv build` and `uv publish`. The build backend is `uv_build`. Configure it under `[tool.uv.build-backend]`.
- **Tool settings**: put project-level uv settings under `[tool.uv]` in `pyproject.toml`, not in a per-user `uv.toml`.
- Commit `pyproject.toml` and `uv.lock` together. CI runs `uv sync --locked`, so it fails if the lockfile is stale.

## Repository layout

```
src/anvil/cli.py       Typer app: global options + command registration
src/anvil/commands/    one module per command (parse input, delegate; no logic)
src/anvil/packs/       built-in facet packs: <axis>/<name>/pack.toml + text/*.md (package data)
src/anvil/model/       spec, context model, pack loading, resolve, merge (pure core)
src/anvil/frontends/   facet choices from user input: CLI flags, and detection in an existing repo
src/anvil/emitters/    compile the context model into AGENTS.md, Claude, and Copilot files
src/anvil/pipeline.py  spec → resolve → merge → emit, write guards, writer
src/anvil/specfile.py  .anvil/spec.toml: facets and hashes of generated files
src/anvil/drift.py     check and sync generated files against the disk
src/anvil/errors.py    project exceptions (AnvilError)
src/anvil/__main__.py  `python -m anvil` (thin)
tests/              pytest suite, mirrors src/ structure
containers/         container files (*.containerfile), engine-agnostic: no BuildKit- or Docker-only syntax
docs/architecture.md  system overview: read before structural changes
docs/adr/           architecture decision records
docs/plans/         implementation plans written by agents
docs/ai/            how the AI context layer works
.claude/rules         path-scoped AI rules
.claude/skills        Agent Skills (reusable workflows)
.claude/agents        subagents
.github/copilot-instructions.md  Copilot's source-control role and limits
.github/git-message-format.md    commit message format
.github/skills        Copilot skills, one per allowed source-control action
```

## Coding conventions

- Type-annotate every function signature. Avoid `Any`. Prefer `collections.abc` types and `X | None`.
- Keep functions small and pure where possible. Push I/O to the edges.
- Use `logging.getLogger(__name__)`, never `print`, for diagnostics. CLI output is the only exception.
- Use `pathlib.Path`, not `os.path`.
- Raise specific exceptions. Never use bare `except:` or swallow errors silently.
- Write docstrings for public modules, classes, and functions, in Google style, and keep them brief.
- Configuration comes from environment variables or config files. Never hard-code secrets or URLs.
- Follow existing patterns before you introduce a new library or abstraction.

## Testing

- Every behaviour change needs a test. Bug fixes start with a failing test.
- Tests are fast, deterministic, and offline. Mock the network, time, and randomness.
- Use plain `assert`, fixtures in `conftest.py`, and `pytest.mark.parametrize` for tables of cases.

## Git & pull requests

GitHub Copilot owns source control for this repo: commits, branches, pushes, pull requests, issues, and PR review. See `.github/copilot-instructions.md`, and `docs/adr/0007-copilot-owns-source-control.md` for the reason. Copilot also reads this file, but the rules in this section bind Claude only. `handoff.sh` tells Copilot so.

- Don't commit, push, or create branches, pull requests, or issues yourself. Leave changes in the working tree.
- When the developer explicitly asks for a source-control action, hand it to Copilot with the `source-control` skill. Never hand off on your own initiative.
- Read-only git commands, such as `git status`, `git diff`, and `git log`, are fine.
- Update docs (`CLAUDE.md`, `docs/architecture.md`, ADRs) in the same change when behaviour or structure changes.

## Boundaries

- **Never** commit secrets, `.env` files, or credentials.
- **Ask first** before you add a dependency, change public APIs, change CI, or delete files.
- Don't disable lint rules, type checks, or tests to make things pass. Fix the cause.

## More context

- Architecture: `docs/architecture.md`
- Decisions: `docs/adr/`
- AI context layout and customization: `docs/ai/README.md`

## Claude Code specifics

- **Scoped rules**: `.claude/rules/*.md` load automatically for matching paths. Add or edit them there.
- **Subagents**: `.claude/agents/` defines `planner`, `reviewer`, and `test-writer`.
- **Skills**: `.claude/skills/` holds the reusable workflows. You invoke these workflows with `/plan-feature`, `/implement-feature`, `/write-tests`, `/review-changes`, `/update-context`, `/run-anvil`, which runs and smoke-tests the CLI, and `/source-control`, which hands source-control requests to Copilot only when the developer asks. Claude can also load `write-adr` and `add-dependency` on its own.
- **Hooks**: after edits, `.claude/settings.json` runs `ruff format` and `ruff check --fix` on changed Python files.
- **MCP**: `.mcp.json` registers Serena (symbol-level code navigation and editing). `.claude/settings.json` runs its session and tool hooks.
- Put personal, uncommitted preferences in `CLAUDE.local.md`. It is git-ignored.
