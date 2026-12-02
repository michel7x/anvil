from pathlib import Path

from typer.testing import CliRunner

from anvil.cli import app

runner = CliRunner()

PROJECT_1 = ["--kind", "rest-api", "--framework", "fastapi", "--db", "mongodb", "--orm", "beanie"]


def test_new_forges_project_into_output_directory(tmp_path: Path) -> None:
    result = runner.invoke(app, ["new", "shop-api", *PROJECT_1, "-o", str(tmp_path)])

    assert result.exit_code == 0, result.output
    assert "Forged 22 files" in result.output
    assert (tmp_path / "shop-api" / "AGENTS.md").is_file()
    assert (tmp_path / "shop-api" / ".anvil" / "spec.toml").is_file()


def test_new_with_single_agent_skips_other_agent_files(tmp_path: Path) -> None:
    result = runner.invoke(app, ["new", "demo", "-a", "claude", "-o", str(tmp_path)])

    assert result.exit_code == 0, result.output
    assert (tmp_path / "demo" / "CLAUDE.md").is_file()
    assert not (tmp_path / "demo" / ".github").exists()


def test_new_dry_run_prints_files_and_writes_nothing(tmp_path: Path) -> None:
    result = runner.invoke(app, ["new", "demo", "--dry-run", "-o", str(tmp_path)])

    assert result.exit_code == 0, result.output
    assert "==> AGENTS.md" in result.output
    assert not (tmp_path / "demo").exists()


def test_new_into_non_empty_directory_needs_force(tmp_path: Path) -> None:
    (tmp_path / "demo").mkdir()
    (tmp_path / "demo" / "README.md").write_text("mine\n", encoding="utf-8")

    refused = runner.invoke(app, ["new", "demo", "-o", str(tmp_path)])
    forced = runner.invoke(app, ["new", "demo", "-o", str(tmp_path), "--force"])

    assert refused.exit_code == 1
    assert "use --force" in refused.output
    assert forced.exit_code == 0, forced.output


def test_new_with_unmet_requirement_fails_with_message(tmp_path: Path) -> None:
    result = runner.invoke(app, ["new", "demo", "--orm", "beanie", "-o", str(tmp_path)])

    assert result.exit_code == 1
    assert "error: orm/beanie requires one of: datastore/mongodb" in result.output
    assert not (tmp_path / "demo").exists()


def test_new_with_unknown_framework_lists_choices(tmp_path: Path) -> None:
    result = runner.invoke(app, ["new", "demo", "--framework", "django", "-o", str(tmp_path)])

    assert result.exit_code == 1
    assert "unknown framework 'django'; choose one of: fastapi" in result.output
