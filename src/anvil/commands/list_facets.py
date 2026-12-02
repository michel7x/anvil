"""``anvil list``: show the available facets by axis."""

import typer

from anvil.errors import AnvilError
from anvil.model.packs import facets_by_axis, load_registry
from anvil.model.spec import BASE_FACET, DEFAULT_AGENTS, DEFAULT_TOOLCHAIN


def list_facets() -> None:
    """List the facets Anvil can compose, grouped by axis. Defaults are marked with *."""
    try:
        registry = load_registry()
    except AnvilError as err:
        typer.echo(f"error: {err}", err=True)
        raise typer.Exit(code=1) from err
    for axis, names in facets_by_axis(registry):
        if axis == BASE_FACET:
            typer.echo(f"{axis}: always applied")
            continue
        defaults = {DEFAULT_TOOLCHAIN.get(axis), *(DEFAULT_AGENTS if axis == "agent" else ())}
        shown = [f"{n}*" if n in defaults else n for n in names]
        typer.echo(f"{axis}: {', '.join(shown)}")
