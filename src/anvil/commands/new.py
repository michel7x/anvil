"""``anvil new``: forge a context-engineering scaffold for a project."""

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
from anvil.frontends.flags import spec_from_flags
from anvil.pipeline import compile_spec, ensure_empty, write_outputs


def new(
    name: Annotated[str, typer.Argument(help="Name of the project to scaffold.")],
    kind: KindOption = None,
    framework: FrameworkOption = None,
    db: DbOption = None,
    orm: OrmOption = None,
    packaging: PackagingOption = None,
    lint: LintOption = None,
    typecheck: TypecheckOption = None,
    test: TestOption = None,
    agent: AgentOption = None,
    output: Annotated[
        Path,
        typer.Option("--output", "-o", help="Directory in which the project folder is created."),
    ] = Path("."),
    force: Annotated[
        bool,
        typer.Option(
            "--force", help="Write into a non-empty directory, overwriting Anvil's files."
        ),
    ] = False,
    dry_run: DryRunOption = False,
) -> None:
    """Forge a context-engineering scaffold for a new Python project from facets."""
    target = output / name
    choices = choices_from_options(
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
        files = compile_spec(spec_from_flags(name, choices))
        if dry_run:
            echo_files(files)
            return
        ensure_empty(target, force=force)
        written = write_outputs(files, target)
    except AnvilError as err:
        typer.echo(f"error: {err}", err=True)
        raise typer.Exit(code=1) from err
    typer.echo(f"Forged {len(written)} files in {target}:")
    for path in written:
        typer.echo(f"  {path.relative_to(target).as_posix()}")
