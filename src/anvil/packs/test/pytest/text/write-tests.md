# Write tests

1. Read the code under test and list its behaviours, including error paths.
2. Find or create the mirrored test file under `tests/`.
3. Write one test per behaviour. Use `parametrize` for input/output tables.
4. For a bug fix, write the failing test first and watch it fail.
5. Run `$run pytest` and make sure everything passes.
