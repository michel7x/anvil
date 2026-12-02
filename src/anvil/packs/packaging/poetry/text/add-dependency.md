# Add a dependency

1. Check that the package is really needed, and that no existing dependency already does the job.
2. Add it with the right command:
   - runtime: `poetry add <pkg>`
   - dev tool: `poetry add --group dev <pkg>`
3. Upgrade an existing one with `poetry update <pkg>`. Remove one with `poetry remove <pkg>`.
4. Run the test suite.
5. Commit `pyproject.toml` and `poetry.lock` together.
