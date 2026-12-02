from pathlib import Path, PurePosixPath

import pytest

from anvil.emitters.base import OutputFile
from anvil.errors import TargetExistsError
from anvil.model.packs import load_registry
from anvil.model.spec import ProjectSpec
from anvil.pipeline import compile_spec, ensure_empty, ensure_no_collisions, write_outputs
from conftest import WritePack


@pytest.fixture
def registry_root(pack_root: Path, write_pack: WritePack) -> Path:
    write_pack("packaging/uv", '[vars]\nrun = "uv run"\n')
    write_pack("agent/claude", "")
    write_pack("agent/copilot", "")
    return pack_root


def test_compile_spec_emits_agents_md_selected_agents_and_spec(registry_root: Path) -> None:
    spec = ProjectSpec("demo", ("packaging/uv", "agent/claude"))

    files = compile_spec(spec, load_registry(registry_root))

    assert [f.path.as_posix() for f in files] == [".anvil/spec.toml", "AGENTS.md", "CLAUDE.md"]


def test_compile_spec_with_both_agents_adds_copilot_files(registry_root: Path) -> None:
    spec = ProjectSpec("demo", ("agent/claude", "agent/copilot"))

    paths = [f.path.as_posix() for f in compile_spec(spec, load_registry(registry_root))]

    assert ".github/copilot-instructions.md" in paths


def test_compile_spec_is_deterministic(registry_root: Path) -> None:
    spec = ProjectSpec("demo", ("packaging/uv", "agent/claude", "agent/copilot"))
    registry = load_registry(registry_root)

    assert compile_spec(spec, registry) == compile_spec(spec, registry)


def _files() -> list[OutputFile]:
    return [
        OutputFile(PurePosixPath("AGENTS.md"), "agents\n"),
        OutputFile(PurePosixPath(".claude/rules/a.md"), "rule\n"),
    ]


def test_write_outputs_creates_target_and_nested_files(tmp_path: Path) -> None:
    target = tmp_path / "demo"

    written = write_outputs(_files(), target)

    assert written == [target / "AGENTS.md", target / ".claude" / "rules" / "a.md"]
    assert (target / ".claude" / "rules" / "a.md").read_text(encoding="utf-8") == "rule\n"


def test_write_outputs_overwrites_only_its_files(tmp_path: Path) -> None:
    (tmp_path / "README.md").write_text("mine\n", encoding="utf-8")
    (tmp_path / "AGENTS.md").write_text("old\n", encoding="utf-8")

    write_outputs(_files(), tmp_path)

    assert (tmp_path / "AGENTS.md").read_text(encoding="utf-8") == "agents\n"
    assert (tmp_path / "README.md").read_text(encoding="utf-8") == "mine\n"


def test_ensure_empty_accepts_missing_and_empty_targets(tmp_path: Path) -> None:
    ensure_empty(tmp_path / "missing", force=False)
    ensure_empty(tmp_path, force=False)


def test_ensure_empty_refuses_non_empty_target_without_force(tmp_path: Path) -> None:
    (tmp_path / "README.md").write_text("mine\n", encoding="utf-8")

    with pytest.raises(TargetExistsError, match="is not empty; use --force"):
        ensure_empty(tmp_path, force=False)


def test_ensure_empty_allows_non_empty_target_with_force(tmp_path: Path) -> None:
    (tmp_path / "README.md").write_text("mine\n", encoding="utf-8")

    ensure_empty(tmp_path, force=True)


def test_ensure_empty_refuses_file_target(tmp_path: Path) -> None:
    target = tmp_path / "demo"
    target.write_text("", encoding="utf-8")

    with pytest.raises(TargetExistsError, match="is not a directory"):
        ensure_empty(target, force=True)


def test_ensure_no_collisions_accepts_repo_without_anvil_files(tmp_path: Path) -> None:
    (tmp_path / "README.md").write_text("mine\n", encoding="utf-8")

    ensure_no_collisions(_files(), tmp_path, force=False)


def test_ensure_no_collisions_lists_existing_outputs(tmp_path: Path) -> None:
    (tmp_path / "AGENTS.md").write_text("mine\n", encoding="utf-8")

    with pytest.raises(TargetExistsError, match=r"already exist: AGENTS\.md; use --force"):
        ensure_no_collisions(_files(), tmp_path, force=False)


def test_ensure_no_collisions_allows_existing_outputs_with_force(tmp_path: Path) -> None:
    (tmp_path / "AGENTS.md").write_text("mine\n", encoding="utf-8")

    ensure_no_collisions(_files(), tmp_path, force=True)


def test_ensure_no_collisions_refuses_missing_directory(tmp_path: Path) -> None:
    with pytest.raises(TargetExistsError, match="is not a directory"):
        ensure_no_collisions(_files(), tmp_path / "missing", force=False)
