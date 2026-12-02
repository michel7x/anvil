from pathlib import Path

import pytest
from typer.testing import CliRunner

from anvil.cli import app

runner = CliRunner()


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    (tmp_path / "pyproject.toml").write_text(
        '[project]\nname = "shop-api"\ndependencies = ["fastapi", "pymongo", "beanie"]\n',
        encoding="utf-8",
    )
    (tmp_path / "uv.lock").write_text("", encoding="utf-8")
    (tmp_path / "README.md").write_text("mine\n", encoding="utf-8")
    return tmp_path


def test_init_detects_facets_and_forges_context(repo: Path) -> None:
    result = runner.invoke(app, ["init", str(repo)])

    assert result.exit_code == 0, result.output
    assert "framework/fastapi: dependency fastapi" in result.output
    assert "kind/rest-api: required by framework/fastapi" in result.output
    assert "orm/beanie" in result.output
    assert "uv run fastapi dev src/shop_api/main.py" in (repo / "AGENTS.md").read_text(
        encoding="utf-8"
    )
    assert (repo / "README.md").read_text(encoding="utf-8") == "mine\n"


def test_init_flags_override_detection(repo: Path) -> None:
    result = runner.invoke(app, ["init", str(repo), "--typecheck", "none", "-a", "claude"])

    assert result.exit_code == 0, result.output
    assert "typecheck/" not in result.output.split("Facets:")[1]
    assert not (repo / ".github").exists()


def test_init_refuses_to_overwrite_existing_context_without_force(repo: Path) -> None:
    (repo / "AGENTS.md").write_text("mine\n", encoding="utf-8")

    refused = runner.invoke(app, ["init", str(repo)])
    forced = runner.invoke(app, ["init", str(repo), "--force"])

    assert refused.exit_code == 1
    assert "already exist: AGENTS.md" in refused.output
    assert forced.exit_code == 0, forced.output


def test_init_dry_run_writes_nothing(repo: Path) -> None:
    result = runner.invoke(app, ["init", str(repo), "--dry-run"])

    assert result.exit_code == 0, result.output
    assert "==> AGENTS.md" in result.output
    assert not (repo / "AGENTS.md").exists()


def test_init_without_pyproject_fails(tmp_path: Path) -> None:
    result = runner.invoke(app, ["init", str(tmp_path)])

    assert result.exit_code == 1
    assert "pyproject.toml not found" in result.output
