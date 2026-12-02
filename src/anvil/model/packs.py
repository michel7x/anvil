"""Knowledge packs: load and validate ``pack.toml`` files into typed records.

A pack lives at ``<root>/python/`` (the base facet) or ``<root>/<axis>/<name>/``.
Its directory path is its facet id. Longer prose lives in Markdown files next to
``pack.toml`` and is referenced by relative path.
"""

import logging
import tomllib
from collections.abc import Mapping
from dataclasses import dataclass
from importlib.resources import files
from importlib.resources.abc import Traversable
from types import MappingProxyType
from typing import Literal

from anvil.errors import PackError
from anvil.model.spec import AXES, BASE_FACET, axis_of, axis_rank

logger = logging.getLogger(__name__)

PACK_FILE = "pack.toml"

type Policy = Literal["unique", "override"]
type Table = Mapping[str, object]

_TOP_KEYS = frozenset(
    {
        "id",
        "description",
        "requires",
        "requires_any",
        "conflicts",
        "detect",
        "detect_files",
        "detect_tools",
        "vars",
        "command",
        "convention",
        "rule",
        "skill",
    }
)
_COMMAND_KEYS = frozenset({"key", "run", "description", "policy", "when"})
_CONVENTION_KEYS = frozenset({"text", "when"})
_RULE_KEYS = frozenset({"id", "description", "scope", "body", "when"})
_SKILL_KEYS = frozenset({"id", "description", "body", "when"})


@dataclass(frozen=True, slots=True)
class CommandRecord:
    """A command a pack contributes. ``run`` may contain ``$var`` placeholders."""

    key: str
    run: str
    description: str
    policy: Policy
    when: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class ConventionRecord:
    """A project-wide convention a pack contributes."""

    text: str
    when: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class RuleRecord:
    """A path-scoped rule a pack contributes. ``body`` is the loaded Markdown."""

    id: str
    description: str
    scope: tuple[str, ...]
    body: str
    when: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class SkillRecord:
    """A skill a pack contributes. ``body`` is the loaded Markdown."""

    id: str
    description: str
    body: str
    when: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class Pack:
    """One facet's knowledge: dependencies, detection markers, variables, and records.

    Detection markers, used by ``anvil init``: ``detect`` lists dependency names,
    ``detect_files`` lists repo-relative files, and ``detect_tools`` lists
    ``[tool.<name>]`` sections of ``pyproject.toml``.
    """

    id: str
    description: str
    requires: tuple[str, ...]
    requires_any: tuple[str, ...]
    conflicts: tuple[str, ...]
    detect: tuple[str, ...]
    detect_files: tuple[str, ...]
    detect_tools: tuple[str, ...]
    variables: tuple[tuple[str, str], ...]
    commands: tuple[CommandRecord, ...]
    conventions: tuple[ConventionRecord, ...]
    rules: tuple[RuleRecord, ...]
    skills: tuple[SkillRecord, ...]

    @property
    def axis(self) -> str:
        """Return the axis this pack belongs to."""
        return axis_of(self.id)


def builtin_root() -> Traversable:
    """Return the directory of the packs shipped with Anvil."""
    return files("anvil").joinpath("packs")


def load_registry(root: Traversable | None = None) -> Mapping[str, Pack]:
    """Load every pack under ``root`` (default: the built-in packs), keyed by facet id.

    Raises:
        PackError: A pack is malformed, or the base pack is missing.
    """
    root = builtin_root() if root is None else root
    packs: dict[str, Pack] = {}
    for facet_id, directory in _pack_dirs(root):
        packs[facet_id] = load_pack(directory, facet_id)
    if BASE_FACET not in packs:
        raise PackError(f"base pack {BASE_FACET!r} is missing from {root}")
    logger.debug("loaded %d packs from %s", len(packs), root)
    return MappingProxyType(dict(sorted(packs.items(), key=lambda kv: (axis_rank(kv[0]), kv[0]))))


def facets_by_axis(registry: Mapping[str, Pack]) -> list[tuple[str, list[str]]]:
    """Group the registry's facets by axis, in precedence order, as short names."""
    grouped: dict[str, list[str]] = {}
    for facet_id in registry:
        grouped.setdefault(axis_of(facet_id), []).append(facet_id.split("/", 1)[-1])
    return sorted(grouped.items(), key=lambda item: AXES.index(item[0]))


def _pack_dirs(root: Traversable) -> list[tuple[str, Traversable]]:
    found: list[tuple[str, Traversable]] = []
    for child in sorted(root.iterdir(), key=lambda t: t.name):
        if not child.is_dir():
            continue
        if child.joinpath(PACK_FILE).is_file():
            found.append((child.name, child))
            continue
        for grandchild in sorted(child.iterdir(), key=lambda t: t.name):
            if grandchild.is_dir() and grandchild.joinpath(PACK_FILE).is_file():
                found.append((f"{child.name}/{grandchild.name}", grandchild))
    return found


def load_pack(directory: Traversable, facet_id: str) -> Pack:
    """Load and validate the pack in ``directory``, whose facet id is ``facet_id``.

    Raises:
        PackError: The file is not valid TOML, a field has the wrong type, an
            unknown key is used, a body file is missing, or a dependency points
            at an axis of equal or higher precedence.
    """
    where = f"{facet_id}/{PACK_FILE}"
    try:
        data = tomllib.loads(directory.joinpath(PACK_FILE).read_text(encoding="utf-8"))
    except tomllib.TOMLDecodeError as err:
        raise PackError(f"{where}: invalid TOML: {err}") from err

    _check_keys(data, _TOP_KEYS, where)
    declared = _str(data, "id", where)
    if declared != facet_id:
        raise PackError(f"{where}: id {declared!r} does not match its directory {facet_id!r}")
    _check_facet_id(facet_id, where)

    requires = _str_list(data, "requires", where)
    requires_any = _str_list(data, "requires_any", where)
    for dependency in (*requires, *requires_any):
        if axis_rank(dependency) >= axis_rank(facet_id):
            raise PackError(
                f"{where}: dependency {dependency!r} must be on an axis of lower precedence"
            )

    return Pack(
        id=facet_id,
        description=_str(data, "description", where, default=""),
        requires=requires,
        requires_any=requires_any,
        conflicts=_str_list(data, "conflicts", where),
        detect=_str_list(data, "detect", where),
        detect_files=_str_list(data, "detect_files", where),
        detect_tools=_str_list(data, "detect_tools", where),
        variables=_variables(data, where),
        commands=tuple(_command(t, where) for t in _tables(data, "command", where)),
        conventions=tuple(_convention(t, where) for t in _tables(data, "convention", where)),
        rules=tuple(_rule(t, directory, where) for t in _tables(data, "rule", where)),
        skills=tuple(_skill(t, directory, where) for t in _tables(data, "skill", where)),
    )


def _check_facet_id(facet_id: str, where: str) -> None:
    axis = axis_of(facet_id)
    if axis not in AXES:
        raise PackError(f"{where}: unknown axis {axis!r}; expected one of {', '.join(AXES)}")
    if (axis == BASE_FACET) != (facet_id == BASE_FACET):
        raise PackError(f"{where}: the {BASE_FACET!r} axis holds only the base pack")


def _command(table: Table, where: str) -> CommandRecord:
    _check_keys(table, _COMMAND_KEYS, f"{where} [[command]]")
    policy = _str(table, "policy", where, default="unique")
    if policy not in ("unique", "override"):
        raise PackError(f"{where}: command policy must be 'unique' or 'override', not {policy!r}")
    return CommandRecord(
        key=_str(table, "key", where),
        run=_str(table, "run", where),
        description=_str(table, "description", where, default=""),
        policy="override" if policy == "override" else "unique",
        when=_str_list(table, "when", where),
    )


def _convention(table: Table, where: str) -> ConventionRecord:
    _check_keys(table, _CONVENTION_KEYS, f"{where} [[convention]]")
    return ConventionRecord(text=_str(table, "text", where), when=_str_list(table, "when", where))


def _rule(table: Table, directory: Traversable, where: str) -> RuleRecord:
    _check_keys(table, _RULE_KEYS, f"{where} [[rule]]")
    scope = _str_list(table, "scope", where)
    if not scope:
        raise PackError(f"{where}: rule {table.get('id')!r} needs at least one scope glob")
    return RuleRecord(
        id=_str(table, "id", where),
        description=_str(table, "description", where),
        scope=scope,
        body=_body(table, directory, where),
        when=_str_list(table, "when", where),
    )


def _skill(table: Table, directory: Traversable, where: str) -> SkillRecord:
    _check_keys(table, _SKILL_KEYS, f"{where} [[skill]]")
    return SkillRecord(
        id=_str(table, "id", where),
        description=_str(table, "description", where),
        body=_body(table, directory, where),
        when=_str_list(table, "when", where),
    )


def _body(table: Table, directory: Traversable, where: str) -> str:
    relative = _str(table, "body", where)
    parts = relative.split("/")
    if relative.startswith("/") or ".." in parts:
        raise PackError(f"{where}: body path {relative!r} must stay inside the pack")
    target = directory.joinpath(*parts)
    if not target.is_file():
        raise PackError(f"{where}: body file {relative!r} not found")
    return target.read_text(encoding="utf-8")


def _variables(data: Table, where: str) -> tuple[tuple[str, str], ...]:
    raw = data.get("vars", {})
    if not isinstance(raw, Mapping):
        raise PackError(f"{where}: 'vars' must be a table")
    pairs: list[tuple[str, str]] = []
    for name, value in raw.items():
        if not isinstance(value, str):
            raise PackError(f"{where}: var {name!r} must be a string")
        pairs.append((str(name), value))
    return tuple(pairs)


def _tables(data: Table, key: str, where: str) -> list[Table]:
    raw = data.get(key, [])
    if not isinstance(raw, list) or not all(isinstance(t, Mapping) for t in raw):
        raise PackError(f"{where}: '{key}' must be an array of tables ([[{key}]])")
    return [t for t in raw if isinstance(t, Mapping)]


def _check_keys(table: Table, allowed: frozenset[str], where: str) -> None:
    unknown = sorted(set(table) - allowed)
    if unknown:
        raise PackError(f"{where}: unknown key(s): {', '.join(unknown)}")


def _str(table: Table, key: str, where: str, default: str | None = None) -> str:
    value = table.get(key, default)
    if not isinstance(value, str):
        problem = "is required" if value is None else "must be a string"
        raise PackError(f"{where}: '{key}' {problem}")
    return value


def _str_list(table: Table, key: str, where: str) -> tuple[str, ...]:
    value = table.get(key, [])
    if not isinstance(value, list) or not all(isinstance(v, str) for v in value):
        raise PackError(f"{where}: '{key}' must be a list of strings")
    return tuple(str(v) for v in value)
