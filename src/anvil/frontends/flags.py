"""Build a project spec from facet choices given as CLI flags."""

from dataclasses import dataclass, fields, replace

from anvil.errors import ResolveError
from anvil.model.spec import DEFAULT_AGENTS, DEFAULT_TOOLCHAIN, ProjectSpec

NONE = "none"
"""Flag value that leaves a toolchain axis unselected, for example ``--typecheck none``."""

TOOLCHAIN_AXES: tuple[str, ...] = ("packaging", "lint", "typecheck", "test")
DOMAIN_AXES: tuple[str, ...] = ("kind", "framework", "datastore", "orm")


@dataclass(frozen=True, slots=True)
class FacetChoices:
    """Short facet names chosen per axis. ``None`` (or empty ``agents``) means unset."""

    kind: str | None = None
    framework: str | None = None
    datastore: str | None = None
    orm: str | None = None
    packaging: str | None = None
    lint: str | None = None
    typecheck: str | None = None
    test: str | None = None
    agents: tuple[str, ...] = ()

    def get(self, axis: str) -> str | None:
        """Return the short name chosen for a single-valued ``axis``."""
        value = getattr(self, axis)
        return value if isinstance(value, str) else None

    def overlay(self, base: FacetChoices) -> FacetChoices:
        """Return these choices, with every unset field taken from ``base``."""
        changes = {f.name: getattr(base, f.name) for f in fields(self) if not getattr(self, f.name)}
        return replace(self, **changes)


def spec_from_flags(name: str, choices: FacetChoices) -> ProjectSpec:
    """Map short names (``fastapi``) to facet ids (``framework/fastapi``).

    Unset toolchain axes use ``DEFAULT_TOOLCHAIN``, and unset agents use
    ``DEFAULT_AGENTS``. ``none`` leaves a toolchain axis unselected.

    Raises:
        ResolveError: The name is empty, or a value is not a short facet name.
    """
    if not name.strip():
        raise ResolveError("project name must not be empty")
    chosen = [
        *((axis, choices.get(axis) or DEFAULT_TOOLCHAIN[axis]) for axis in TOOLCHAIN_AXES),
        *((axis, choices.get(axis)) for axis in DOMAIN_AXES),
    ]
    facets = [_facet(axis, value) for axis, value in chosen if value and value != NONE]
    for agent in dict.fromkeys(choices.agents or DEFAULT_AGENTS):
        facets.append(_facet("agent", agent))
    return ProjectSpec(name, tuple(facets))


def _facet(axis: str, value: str) -> str:
    short = value.strip().lower()
    if not short or "/" in short:
        raise ResolveError(f"invalid {axis} {value!r}: use a short name such as 'fastapi'")
    return f"{axis}/{short}"
