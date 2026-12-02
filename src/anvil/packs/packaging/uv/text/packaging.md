# Packaging rules (uv)

`uv` owns these files. Change them with uv commands, not by hand:

| Change | Command |
|--------|---------|
| Add / remove a runtime dependency | `uv add <pkg>` / `uv remove <pkg>` |
| Add a dev dependency | `uv add --dev <pkg>` |
| Upgrade a dependency | `uv lock --upgrade-package <pkg>` |
| Pin the Python version | `uv python pin <version>` |
| Bump the project version | `uv version --bump patch` |

- Never edit `uv.lock` by hand. Commit `pyproject.toml` and `uv.lock` together.
- Hand-edit only tool settings (`[tool.*]`) and descriptive `[project]` metadata, then run `uv lock`.
- Never add `setup.py`, `setup.cfg`, or `requirements*.txt` files.
