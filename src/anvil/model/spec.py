"""Project spec: the facets selected for a project, and the facet axes."""

import re
from collections.abc import Mapping
from dataclasses import dataclass
from types import MappingProxyType

BASE_FACET = "python"
"""The base facet, applied to every project."""

AXES: tuple[str, ...] = (
    "python",
    "packaging",
    "lint",
    "typecheck",
    "test",
    "kind",
    "framework",
    "datastore",
    "orm",
    "agent",
)
"""Facet axes in precedence order: later axes override earlier ones."""

MULTI_VALUED: frozenset[str] = frozenset({"agent"})
"""Axes that accept more than one facet."""

DEFAULT_TOOLCHAIN: Mapping[str, str] = MappingProxyType(
    {
        "packaging": "uv",
        "lint": "ruff",
        "typecheck": "mypy",
        "test": "pytest",
    }
)
"""Toolchain used when no toolchain flag is given."""

DEFAULT_AGENTS: tuple[str, ...] = ("claude", "copilot")
"""Agents targeted when no agent flag is given."""


def axis_of(facet_id: str) -> str:
    """Return the axis of a facet id (``framework/fastapi`` → ``framework``)."""
    return facet_id.split("/", 1)[0]


def axis_rank(facet_id: str) -> int:
    """Return the precedence rank of a facet's axis, or ``len(AXES)`` if unknown."""
    axis = axis_of(facet_id)
    return AXES.index(axis) if axis in AXES else len(AXES)


def package_name(project_name: str) -> str:
    """Normalize a project name to a Python package name (``Shop-API`` → ``shop_api``)."""
    return re.sub(r"[^0-9a-zA-Z]+", "_", project_name).strip("_").lower()


@dataclass(frozen=True, slots=True)
class ProjectSpec:
    """A project name and the facets selected for it.

    Attributes:
        name: Project name, as given on the command line.
        facets: Selected facet ids, excluding the base facet, which is always applied.
    """

    name: str
    facets: tuple[str, ...]

    @property
    def all_facets(self) -> tuple[str, ...]:
        """Return the base facet plus the selected facets, sorted by precedence."""
        selected = {BASE_FACET, *self.facets}
        return tuple(sorted(selected, key=lambda f: (axis_rank(f), f)))
