import pytest
from typer.testing import CliRunner

from anvil.cli import app
from anvil.errors import PackError

runner = CliRunner()


@pytest.mark.parametrize(
    "line",
    [
        "python: always applied",
        "packaging: poetry, uv*",
        "typecheck: mypy*, pyright",
        "framework: fastapi, flask",
        "orm: beanie, sqlalchemy",
        "agent: claude*, copilot*",
    ],
)
def test_list_shows_facets_by_axis_with_defaults_marked(line: str) -> None:
    result = runner.invoke(app, ["list"])

    assert result.exit_code == 0
    assert line in result.output.splitlines()


def test_list_reports_pack_errors(monkeypatch: pytest.MonkeyPatch) -> None:
    def broken() -> None:
        raise PackError("kind/cli/pack.toml: invalid TOML")

    monkeypatch.setattr("anvil.commands.list_facets.load_registry", broken)

    result = runner.invoke(app, ["list"])

    assert result.exit_code == 1
    assert "error: kind/cli/pack.toml: invalid TOML" in result.output
