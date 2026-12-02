from pathlib import Path

import pytest
from typer.testing import CliRunner

from anvil.cli import app

runner = CliRunner()


@pytest.fixture
def project(tmp_path: Path) -> Path:
    result = runner.invoke(app, ["new", "demo", "-o", str(tmp_path)])
    assert result.exit_code == 0, result.output
    return tmp_path / "demo"


def test_check_is_clean_right_after_new(project: Path) -> None:
    result = runner.invoke(app, ["check", str(project)])

    assert result.exit_code == 0, result.output
    assert "context is up to date" in result.output


def test_check_reports_edited_and_missing_files(project: Path) -> None:
    (project / "CLAUDE.md").write_text("my edits\n", encoding="utf-8")
    (project / "AGENTS.md").unlink()

    result = runner.invoke(app, ["check", str(project)])

    assert result.exit_code == 1
    assert "modified: CLAUDE.md" in result.output
    assert "missing: AGENTS.md" in result.output
    assert "run `anvil sync`" in result.output


def test_check_without_spec_file_fails(tmp_path: Path) -> None:
    result = runner.invoke(app, ["check", str(tmp_path)])

    assert result.exit_code == 1
    assert "run `anvil init` or `anvil new` first" in result.output


def test_sync_restores_missing_files(project: Path) -> None:
    (project / "AGENTS.md").unlink()

    result = runner.invoke(app, ["sync", str(project)])

    assert result.exit_code == 0, result.output
    assert "write: AGENTS.md" in result.output
    assert (project / "AGENTS.md").is_file()


def test_sync_on_current_context_changes_nothing(project: Path) -> None:
    result = runner.invoke(app, ["sync", str(project)])

    assert result.exit_code == 0, result.output
    assert "context is up to date" in result.output


def test_round_trip_edit_conflict_then_force(project: Path) -> None:
    (project / "CLAUDE.md").write_text("my edits\n", encoding="utf-8")

    refused = runner.invoke(app, ["sync", str(project)])
    dry = runner.invoke(app, ["sync", str(project), "--force", "--dry-run"])
    still_edited = (project / "CLAUDE.md").read_text(encoding="utf-8")
    forced = runner.invoke(app, ["sync", str(project), "--force"])
    after = runner.invoke(app, ["check", str(project)])

    assert refused.exit_code == 1
    assert "edited by hand: CLAUDE.md" in refused.output
    assert "Would write" in dry.output
    assert still_edited == "my edits\n"
    assert forced.exit_code == 0, forced.output
    assert after.exit_code == 0, after.output


def test_sync_reports_spec_file_errors(tmp_path: Path) -> None:
    result = runner.invoke(app, ["sync", str(tmp_path)])

    assert result.exit_code == 1
    assert "error:" in result.output
