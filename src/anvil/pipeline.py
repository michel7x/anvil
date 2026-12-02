"""Forge pipeline: spec → resolve → merge → emit → write."""

import logging
from collections.abc import Iterable, Mapping
from pathlib import Path

from anvil import specfile
from anvil.emitters import EMITTERS, agents_md
from anvil.emitters.base import OutputFile
from anvil.errors import TargetExistsError
from anvil.model.merge import build_model
from anvil.model.packs import Pack, load_registry
from anvil.model.resolve import resolve
from anvil.model.spec import ProjectSpec

logger = logging.getLogger(__name__)


def compile_spec(spec: ProjectSpec, registry: Mapping[str, Pack] | None = None) -> list[OutputFile]:
    """Return every file to write for ``spec``, sorted by path. Writes nothing.

    The last step renders ``.anvil/spec.toml``, which records the facets and the
    hash of every other output.

    Raises:
        AnvilError: A pack is invalid, or the facets cannot be resolved or merged.
    """
    registry = load_registry() if registry is None else registry
    packs = resolve(spec, registry)
    model = build_model(spec, packs)
    outputs = agents_md.emit(model)
    for pack in packs:
        emitter = EMITTERS.get(pack.id)
        if emitter is not None:
            outputs.extend(emitter(model))
    outputs.append(specfile.render(model, outputs))
    return sorted(outputs, key=lambda f: f.path.as_posix())


def ensure_empty(target: Path, *, force: bool) -> None:
    """Check that ``target`` is absent or an empty directory, unless ``force`` is set.

    Raises:
        TargetExistsError: ``target`` is a file, or a non-empty directory without ``force``.
    """
    if target.exists() and not target.is_dir():
        raise TargetExistsError(f"{target} exists and is not a directory")
    if target.is_dir() and any(target.iterdir()) and not force:
        raise TargetExistsError(f"{target} is not empty; use --force to overwrite Anvil's files")


def ensure_no_collisions(files: Iterable[OutputFile], target: Path, *, force: bool) -> None:
    """Check that no output already exists under ``target``, unless ``force`` is set.

    Raises:
        TargetExistsError: ``target`` is not a directory, or files exist without ``force``.
    """
    if not target.is_dir():
        raise TargetExistsError(f"{target} is not a directory")
    existing = [f.path.as_posix() for f in files if target.joinpath(*f.path.parts).exists()]
    if existing and not force:
        raise TargetExistsError(
            f"these files already exist: {', '.join(existing)}; use --force to overwrite them"
        )


def write_outputs(files: Iterable[OutputFile], target: Path) -> list[Path]:
    """Write ``files`` under ``target`` and return the written paths.

    Files that Anvil does not generate are never touched.
    """
    written: list[Path] = []
    for file in files:
        path = target.joinpath(*file.path.parts)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(file.content, encoding="utf-8", newline="\n")
        logger.debug("wrote %s", path)
        written.append(path)
    return written
