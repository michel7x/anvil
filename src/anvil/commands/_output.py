"""Output helpers shared by commands."""

from collections.abc import Iterable

import typer

from anvil.emitters.base import OutputFile


def echo_files(files: Iterable[OutputFile]) -> None:
    """Print each file's path and content, for ``--dry-run``."""
    for file in files:
        typer.echo(f"==> {file.path.as_posix()}")
        typer.echo(file.content)
