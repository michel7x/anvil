"""``anvil check``: verify that a project's context files are current."""

from pathlib import Path
from typing import Annotated

import typer

from anvil import drift, specfile
from anvil.errors import AnvilError
from anvil.pipeline import compile_spec


def check(
    path: Annotated[Path, typer.Argument(help="Project to check.")] = Path("."),
) -> None:
    """Check that the context files match .anvil/spec.toml and the installed packs."""
    try:
        recorded = specfile.read(path)
        report = drift.check(compile_spec(recorded.spec), path, recorded.hashes)
    except AnvilError as err:
        typer.echo(f"error: {err}", err=True)
        raise typer.Exit(code=1) from err
    if report.clean:
        typer.echo("context is up to date")
        return
    for label, paths in (
        ("missing", report.missing),
        ("modified", report.modified),
        ("stale", report.stale),
    ):
        for relative in paths:
            typer.echo(f"{label}: {relative}")
    typer.echo("context is out of date; run `anvil sync` to update it", err=True)
    raise typer.Exit(code=1)
