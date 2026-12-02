# Add a dependency

1. Check that the package is really needed, and that no existing dependency already does the job.
2. Add it with the right command:
   - runtime: `uv add <pkg>`
   - dev tool: `uv add --dev <pkg>`
3. Upgrade an existing one with `uv lock --upgrade-package <pkg> && uv sync`. Remove one with `uv remove <pkg>`.
4. Run the test suite.
5. Commit `pyproject.toml` and `uv.lock` together.
