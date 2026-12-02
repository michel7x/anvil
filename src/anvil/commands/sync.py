"""``anvil sync``: regenerate a project's context files from its spec."""

from pathlib import Path
from typing import Annotated

import typer

from anvil import drift, specfile
from anvil.errors import AnvilError
from anvil.pipeline import compile_spec


def sync(
    path: Annotated[Path, typer.Argument(help="Project to sync.")] = Path("."),
    force: Annotated[
        bool, typer.Option("--force", help="Overwrite or remove files edited by hand.")
    ] = False,
    dry_run: Annotated[bool, typer.Option("--dry-run", help="Print the changes only.")] = False,
) -> None:
    """Regenerate the context files from .anvil/spec.toml, keeping hand edits safe."""
    try:
        recorded = specfile.read(path)
        plan = drift.plan_sync(compile_spec(recorded.spec), path, recorded.hashes, force=force)
    except AnvilError as err:
        typer.echo(f"error: {err}", err=True)
        raise typer.Exit(code=1) from err
    if not plan.write and not plan.remove:
        typer.echo("context is up to date")
        return
    if not dry_run:
        drift.apply_sync(plan, path)
    summary = f"{len(plan.write)} files and remove {len(plan.remove)} files in {path}:"
    typer.echo(f"Would write {summary}" if dry_run else f"Synced: write {summary}")
    for file in plan.write:
        typer.echo(f"  write: {file.path.as_posix()}")
    for relative in plan.remove:
        typer.echo(f"  remove: {relative}")
