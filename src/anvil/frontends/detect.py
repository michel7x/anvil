"""Detect a project's facets from an existing Python repository, for ``anvil init``.

Detection only reads files. It never imports or runs project code. Dependencies
come from ``pyproject.toml`` only; lockfiles serve as file markers and are never
parsed, because their transitive dependencies would cause false matches.
"""

import logging
import re
import tomllib
from collections.abc import Iterator, Mapping
from dataclasses import dataclass
from pathlib import Path

from anvil.errors import DetectError
from anvil.frontends.flags import DOMAIN_AXES, TOOLCHAIN_AXES, FacetChoices
from anvil.model.packs import Pack
from anvil.model.spec import axis_of

logger = logging.getLogger(__name__)

DETECTED_AXES: tuple[str, ...] = (*TOOLCHAIN_AXES, *DOMAIN_AXES)
FLAG_FOR_AXIS: Mapping[str, str] = {"datastore": "--db"}

_REQUIREMENT_NAME = re.compile(r"\s*([A-Za-z0-9][A-Za-z0-9._-]*)")


@dataclass(frozen=True, slots=True)
class Detection:
    """What was found in a repository: its name, the facet choices, and why."""

    name: str
    choices: FacetChoices
    evidence: tuple[str, ...]


def normalize(name: str) -> str:
    """Normalize a distribution name per PEP 503 (``Flask_SQLAlchemy`` → ``flask-sqlalchemy``)."""
    return re.sub(r"[-_.]+", "-", name).lower()


def detect(path: Path, registry: Mapping[str, Pack]) -> Detection:
    """Detect the facets of the Python project at ``path``.

    For each detectable axis, a pack matches when one of its markers is found.
    One match selects the facet. No match leaves the axis unset. If ``kind`` is
    unset, it is taken from the detected framework's ``requires``.

    Raises:
        DetectError: ``pyproject.toml`` is missing or invalid, or several facets
            match on one axis.
    """
    pyproject = _read_pyproject(path)
    dependencies = dependency_names(pyproject)
    tool = pyproject.get("tool")
    tools = frozenset(tool) if isinstance(tool, dict) else frozenset()

    chosen: dict[str, str] = {}
    evidence: list[str] = []
    for axis in DETECTED_AXES:
        matches = [
            (pack, reason)
            for pack in registry.values()
            if pack.axis == axis and (reason := _match(pack, path, dependencies, tools)) is not None
        ]
        if len(matches) > 1:
            names = ", ".join(pack.id for pack, _ in matches)
            flag = FLAG_FOR_AXIS.get(axis, f"--{axis}")
            raise DetectError(f"several {axis} facets detected ({names}); pass {flag} to choose")
        if matches:
            pack, reason = matches[0]
            chosen[axis] = pack.id.split("/", 1)[1]
            evidence.append(f"{pack.id}: {reason}")

    if "kind" not in chosen and "framework" in chosen:
        framework = registry[f"framework/{chosen['framework']}"]
        kinds = [r for r in framework.requires if axis_of(r) == "kind"]
        if len(kinds) == 1:
            chosen["kind"] = kinds[0].split("/", 1)[1]
            evidence.append(f"{kinds[0]}: required by {framework.id}")

    choices = FacetChoices(
        kind=chosen.get("kind"),
        framework=chosen.get("framework"),
        datastore=chosen.get("datastore"),
        orm=chosen.get("orm"),
        packaging=chosen.get("packaging"),
        lint=chosen.get("lint"),
        typecheck=chosen.get("typecheck"),
        test=chosen.get("test"),
    )
    return Detection(_project_name(pyproject, path), choices, tuple(evidence))


def dependency_names(pyproject: Mapping[str, object]) -> frozenset[str]:
    """Return the normalized names of every dependency declared in ``pyproject``.

    Reads PEP 621 dependencies and extras, PEP 735 dependency groups, and Poetry's
    dependency tables. Entries of an unexpected type are skipped.
    """
    return frozenset(normalize(n) for n in _declared(pyproject) if normalize(n) != "python")


def _declared(pyproject: Mapping[str, object]) -> Iterator[str]:
    project = _table(pyproject, "project")
    yield from _requirements(project.get("dependencies"))
    for extra in _table(project, "optional-dependencies").values():
        yield from _requirements(extra)
    for group in _table(pyproject, "dependency-groups").values():
        yield from _requirements(group)

    poetry = _table(_table(pyproject, "tool"), "poetry")
    yield from _table(poetry, "dependencies")
    yield from _table(poetry, "dev-dependencies")
    for group in _table(poetry, "group").values():
        if isinstance(group, dict):
            yield from _table(group, "dependencies")


def _requirements(value: object) -> Iterator[str]:
    if not isinstance(value, list):
        return
    for entry in value:
        if isinstance(entry, str) and (match := _REQUIREMENT_NAME.match(entry)):
            yield match.group(1)


def _table(data: Mapping[str, object], key: str) -> dict[str, object]:
    value = data.get(key)
    return value if isinstance(value, dict) else {}


def _match(
    pack: Pack, path: Path, dependencies: frozenset[str], tools: frozenset[str]
) -> str | None:
    for name in pack.detect:
        if normalize(name) in dependencies:
            return f"dependency {normalize(name)}"
    for tool in pack.detect_tools:
        if tool in tools:
            return f"[tool.{tool}] in pyproject.toml"
    for marker in pack.detect_files:
        if path.joinpath(*marker.split("/")).is_file():
            return f"file {marker}"
    return None


def _read_pyproject(path: Path) -> dict[str, object]:
    if not path.is_dir():
        raise DetectError(f"{path} is not a directory")
    pyproject = path / "pyproject.toml"
    if not pyproject.is_file():
        raise DetectError(f"{pyproject} not found; anvil init needs a Python project")
    try:
        data = tomllib.loads(pyproject.read_text(encoding="utf-8"))
    except tomllib.TOMLDecodeError as err:
        raise DetectError(f"{pyproject}: invalid TOML: {err}") from err
    logger.debug("read %s", pyproject)
    return data


def _project_name(pyproject: Mapping[str, object], path: Path) -> str:
    for table in (_table(pyproject, "project"), _table(_table(pyproject, "tool"), "poetry")):
        name = table.get("name")
        if isinstance(name, str) and name.strip():
            return name
    return path.resolve().name
