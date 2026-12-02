from pathlib import Path, PurePosixPath

import pytest

from anvil.drift import DriftReport, apply_sync, check, plan_sync
from anvil.emitters.base import OutputFile
from anvil.errors import SyncConflictError
from anvil.specfile import SPEC_PATH, digest

FILES = [
    OutputFile(PurePosixPath("AGENTS.md"), "agents v2\n"),
    OutputFile(PurePosixPath(".claude/rules/api.md"), "api v2\n"),
    OutputFile(SPEC_PATH, "spec v2\n"),
]


def _put(target: Path, relative: str, content: str) -> None:
    path = target.joinpath(*relative.split("/"))
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def _get(target: Path, relative: str) -> str:
    return target.joinpath(*relative.split("/")).read_text(encoding="utf-8")


def _forge(target: Path) -> None:
    for file in FILES:
        _put(target, file.path.as_posix(), file.content)


def test_check_is_clean_when_disk_matches(tmp_path: Path) -> None:
    _forge(tmp_path)

    report = check(FILES, tmp_path, {})

    assert report == DriftReport((), (), ())
    assert report.clean


def test_check_reports_missing_modified_and_stale(tmp_path: Path) -> None:
    _forge(tmp_path)
    (tmp_path / "AGENTS.md").unlink()
    _put(tmp_path, ".claude/rules/api.md", "edited\n")
    _put(tmp_path, ".claude/rules/old.md", "old\n")

    report = check(FILES, tmp_path, {".claude/rules/old.md": digest("old\n"), "gone.md": "x"})

    assert report == DriftReport(
        ("AGENTS.md",), (".claude/rules/api.md",), (".claude/rules/old.md",)
    )
    assert not report.clean


def test_sync_writes_missing_and_overwrites_unedited_files(tmp_path: Path) -> None:
    _put(tmp_path, "AGENTS.md", "agents v1\n")
    _put(tmp_path, SPEC_PATH.as_posix(), "spec v1\n")
    hashes = {"AGENTS.md": digest("agents v1\n")}

    plan = plan_sync(FILES, tmp_path, hashes, force=False)
    apply_sync(plan, tmp_path)

    assert sorted(f.path.as_posix() for f in plan.write) == [
        ".anvil/spec.toml",
        ".claude/rules/api.md",
        "AGENTS.md",
    ]
    assert _get(tmp_path, "AGENTS.md") == "agents v2\n"
    assert _get(tmp_path, ".claude/rules/api.md") == "api v2\n"


def test_sync_leaves_matching_files_unchanged(tmp_path: Path) -> None:
    _forge(tmp_path)

    plan = plan_sync(FILES, tmp_path, {}, force=False)

    assert plan.write == ()
    assert sorted(plan.unchanged) == [".anvil/spec.toml", ".claude/rules/api.md", "AGENTS.md"]


@pytest.mark.parametrize(
    "hashes",
    [{"AGENTS.md": digest("agents v1\n")}, {}],
    ids=["edited-by-hand", "no-recorded-hash"],
)
def test_sync_refuses_to_overwrite_edited_or_unhashed_files(
    tmp_path: Path, hashes: dict[str, str]
) -> None:
    _put(tmp_path, "AGENTS.md", "my edits\n")

    with pytest.raises(SyncConflictError, match=r"edited by hand: AGENTS\.md; .*--force"):
        plan_sync(FILES, tmp_path, hashes, force=False)

    assert _get(tmp_path, "AGENTS.md") == "my edits\n"


def test_sync_with_force_overwrites_edited_files(tmp_path: Path) -> None:
    _put(tmp_path, "AGENTS.md", "my edits\n")

    apply_sync(plan_sync(FILES, tmp_path, {}, force=True), tmp_path)

    assert _get(tmp_path, "AGENTS.md") == "agents v2\n"


def test_sync_removes_unedited_stale_files_and_empty_directories(tmp_path: Path) -> None:
    _forge(tmp_path)
    _put(tmp_path, ".claude/skills/old/SKILL.md", "old\n")

    plan = plan_sync(FILES, tmp_path, {".claude/skills/old/SKILL.md": digest("old\n")}, force=False)
    apply_sync(plan, tmp_path)

    assert plan.remove == (".claude/skills/old/SKILL.md",)
    assert not (tmp_path / ".claude" / "skills").exists()
    assert (tmp_path / ".claude" / "rules" / "api.md").is_file()


def test_sync_treats_edited_stale_file_as_conflict(tmp_path: Path) -> None:
    _forge(tmp_path)
    _put(tmp_path, "old.md", "my edits\n")

    with pytest.raises(SyncConflictError, match=r"old\.md"):
        plan_sync(FILES, tmp_path, {"old.md": digest("old\n")}, force=False)


def test_sync_never_touches_unrelated_files(tmp_path: Path) -> None:
    _put(tmp_path, "README.md", "mine\n")

    apply_sync(plan_sync(FILES, tmp_path, {}, force=True), tmp_path)

    assert _get(tmp_path, "README.md") == "mine\n"
