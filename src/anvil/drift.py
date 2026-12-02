"""Compare a project's context files with what its spec compiles to, and bring them in line.

``check`` reports drift. ``plan_sync`` and ``apply_sync`` regenerate the files,
using the hashes in ``.anvil/spec.toml`` to tell untouched files (safe to
overwrite or remove) from files edited by hand (conflicts).
"""

import logging
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path

from anvil.emitters.base import OutputFile
from anvil.errors import SyncConflictError
from anvil.pipeline import write_outputs
from anvil.specfile import SPEC_PATH, digest

logger = logging.getLogger(__name__)


@dataclass(frozen=True, slots=True)
class DriftReport:
    """Differences between the files on disk and the expected files."""

    missing: tuple[str, ...]
    modified: tuple[str, ...]
    stale: tuple[str, ...]

    @property
    def clean(self) -> bool:
        """Return whether the files on disk match the expected files exactly."""
        return not (self.missing or self.modified or self.stale)


@dataclass(frozen=True, slots=True)
class SyncPlan:
    """What a sync will do: files to write, paths to remove, and paths left as they are."""

    write: tuple[OutputFile, ...]
    remove: tuple[str, ...]
    unchanged: tuple[str, ...]


def check(files: Sequence[OutputFile], target: Path, hashes: Mapping[str, str]) -> DriftReport:
    """Report expected files that are missing or differ, and stale files still on disk.

    A stale file is listed in ``hashes`` (the previous outputs) but no longer expected.
    """
    missing: list[str] = []
    modified: list[str] = []
    expected = _by_path(files)
    for path, content in expected.items():
        disk = _read(target, path)
        if disk is None:
            missing.append(path)
        elif disk != content:
            modified.append(path)
    stale = [p for p in sorted(hashes) if p not in expected and _read(target, p) is not None]
    return DriftReport(tuple(missing), tuple(modified), tuple(stale))


def plan_sync(
    files: Sequence[OutputFile], target: Path, hashes: Mapping[str, str], *, force: bool
) -> SyncPlan:
    """Plan how to bring ``target`` in line with ``files``.

    A file is overwritten when it is missing, or when its content still matches
    its recorded hash. A stale file is removed when its content still matches its
    recorded hash. The spec file itself is always Anvil's to rewrite. Any other
    difference is a conflict.

    Raises:
        SyncConflictError: Some files were edited by hand (or have no recorded
            hash) and ``force`` is off.
    """
    write: list[OutputFile] = []
    unchanged: list[str] = []
    conflicts: list[str] = []
    expected = _by_path(files)
    for file in files:
        path = file.path.as_posix()
        disk = _read(target, path)
        if disk == file.content:
            unchanged.append(path)
            continue
        if disk is not None and file.path != SPEC_PATH and hashes.get(path) != digest(disk):
            conflicts.append(path)
        write.append(file)

    remove: list[str] = []
    for path in sorted(hashes):
        disk = _read(target, path)
        if path in expected or disk is None:
            continue
        if digest(disk) != hashes[path]:
            conflicts.append(path)
        remove.append(path)

    if conflicts and not force:
        raise SyncConflictError(
            f"edited by hand: {', '.join(sorted(conflicts))}; "
            "review them, then run `anvil sync --force` to overwrite"
        )
    return SyncPlan(tuple(write), tuple(remove), tuple(unchanged))


def apply_sync(plan: SyncPlan, target: Path) -> None:
    """Write and remove the files in ``plan``, then prune directories it left empty."""
    write_outputs(plan.write, target)
    for relative in plan.remove:
        path = target.joinpath(*relative.split("/"))
        path.unlink()
        logger.debug("removed %s", path)
        _prune_empty_parents(path.parent, target)


def _prune_empty_parents(directory: Path, target: Path) -> None:
    root = target.resolve()
    current = directory.resolve()
    while current != root and root in current.parents and not any(current.iterdir()):
        current.rmdir()
        current = current.parent


def _by_path(files: Sequence[OutputFile]) -> dict[str, str]:
    return {f.path.as_posix(): f.content for f in files}


def _read(target: Path, relative: str) -> str | None:
    path = target.joinpath(*relative.split("/"))
    if not path.is_file():
        return None
    return path.read_text(encoding="utf-8", newline="")
