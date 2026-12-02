"""Resolve a project spec against the pack registry."""

from collections.abc import Mapping

from anvil.errors import ResolveError
from anvil.model.packs import Pack
from anvil.model.spec import MULTI_VALUED, ProjectSpec, axis_of, axis_rank


def resolve(spec: ProjectSpec, registry: Mapping[str, Pack]) -> tuple[Pack, ...]:
    """Return the packs for ``spec`` in precedence order.

    Packs may only depend on axes of lower precedence (checked when they load),
    so precedence order is also a valid dependency order.

    Raises:
        ResolveError: A facet is unknown, a single-valued axis has two facets, a
            ``requires`` or ``requires_any`` is not met, or two facets conflict.
    """
    selected = spec.all_facets
    for facet in selected:
        if facet not in registry:
            raise ResolveError(_unknown(facet, registry))

    seen: dict[str, str] = {}
    for facet in selected:
        axis = axis_of(facet)
        if axis in seen and axis not in MULTI_VALUED:
            raise ResolveError(f"choose one {axis}: {seen[axis]!r} and {facet!r} both selected")
        seen.setdefault(axis, facet)

    chosen = set(selected)
    for facet in selected:
        pack = registry[facet]
        missing = [r for r in pack.requires if r not in chosen]
        if missing:
            raise ResolveError(f"{facet} requires {', '.join(missing)}")
        if pack.requires_any and not chosen.intersection(pack.requires_any):
            raise ResolveError(f"{facet} requires one of: {', '.join(pack.requires_any)}")
        clashes = [c for c in pack.conflicts if c in chosen]
        if clashes:
            raise ResolveError(f"{facet} conflicts with {', '.join(clashes)}")

    return tuple(registry[f] for f in sorted(selected, key=lambda f: (axis_rank(f), f)))


def _unknown(facet: str, registry: Mapping[str, Pack]) -> str:
    axis = axis_of(facet)
    options = [f.split("/", 1)[1] for f in registry if "/" in f and axis_of(f) == axis]
    if not options:
        return f"unknown facet {facet!r}"
    return f"unknown {axis} {facet.split('/', 1)[-1]!r}; choose one of: {', '.join(options)}"
