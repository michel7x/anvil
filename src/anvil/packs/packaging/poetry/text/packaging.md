# Packaging rules (Poetry)

Poetry owns these files. Change them with Poetry commands, not by hand:

| Change | Command |
|--------|---------|
| Add / remove a runtime dependency | `poetry add <pkg>` / `poetry remove <pkg>` |
| Add a dev dependency | `poetry add --group dev <pkg>` |
| Upgrade a dependency | `poetry update <pkg>` |
| Refresh the lockfile after a metadata edit | `poetry lock` |
| Bump the project version | `poetry version patch` |

- Never edit `poetry.lock` by hand. Commit `pyproject.toml` and `poetry.lock` together.
- Hand-edit only tool settings (`[tool.*]`) and descriptive project metadata, then run `poetry lock`.
- Never add `setup.py`, `setup.cfg`, or `requirements*.txt` files. Generate one with `poetry export` only when another system needs it.
