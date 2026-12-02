"""``anvil init``: adopt an existing Python repository."""

from pathlib import Path
from typing import Annotated

import typer

from anvil.commands._options import (
    AgentOption,
    DbOption,
    DryRunOption,
    FrameworkOption,
    KindOption,
    LintOption,
    OrmOption,
    PackagingOption,
    TestOption,
    TypecheckOption,
    choices_from_options,
)
from anvil.commands._output import echo_files
from anvil.errors import AnvilError
from anvil.frontends.detect import detect
from anvil.frontends.flags import spec_from_flags
from anvil.model.packs import load_registry
from anvil.pipeline import compile_spec, ensure_no_collisions, write_outputs


def init(
    path: Annotated[Path, typer.Argument(help="Repository to adopt.")] = Path("."),
    kind: KindOption = None,
    framework: FrameworkOption = None,
    db: DbOption = None,
    orm: OrmOption = None,
    packaging: PackagingOption = None,
    lint: LintOption = None,
    typecheck: TypecheckOption = None,
    test: TestOption = None,
    agent: AgentOption = None,
    force: Annotated[
        bool, typer.Option("--force", help="Overwrite context files that already exist.")
    ] = False,
    dry_run: DryRunOption = False,
) -> None:
    """Detect an existing Python repository's facets and forge its context. Flags win."""
    flags = choices_from_options(
        kind=kind,
        framework=framework,
        db=db,
        orm=orm,
        packaging=packaging,
        lint=lint,
        typecheck=typecheck,
        test=test,
        agent=agent,
    )
    try:
        registry = load_registry()
        detection = detect(path, registry)
        spec = spec_from_flags(detection.name, flags.overlay(detection.choices))
        files = compile_spec(spec, registry)
        typer.echo("Detected:")
        for line in detection.evidence or ("nothing; using defaults and flags",):
            typer.echo(f"  {line}")
        typer.echo(f"Facets: {', '.join(spec.all_facets)}")
        if dry_run:
            echo_files(files)
            return
        ensure_no_collisions(files, path, force=force)
        written = write_outputs(files, path)
    except AnvilError as err:
        typer.echo(f"error: {err}", err=True)
        raise typer.Exit(code=1) from err
    typer.echo(f"Forged {len(written)} files in {path}:")
    for written_path in written:
        typer.echo(f"  {written_path.relative_to(path).as_posix()}")
