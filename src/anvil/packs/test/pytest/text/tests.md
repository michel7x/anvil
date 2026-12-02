# Testing rules

- Use pytest only, not `unittest.TestCase`. Write plain functions named `test_<behaviour>`.
- Mirror the source layout: `src/$package_name/foo/bar.py` → `tests/foo/test_bar.py`.
- Structure each test as Arrange / Act / Assert, and assert one behaviour per test.
- Use `@pytest.mark.parametrize` for tables of cases instead of loops.
- Use the built-in fixtures: `tmp_path`, `monkeypatch`, `caplog`, `capsys`. Put shared fixtures in `conftest.py`.
- Tests are fast, deterministic, and offline. Mock the network, the clock, and randomness.
- Assert exceptions with `pytest.raises(SpecificError, match="...")`.
