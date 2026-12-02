"""Option types shared by the commands that select facets (``new``, ``init``)."""

from typing import Annotated

import typer

from anvil.frontends.flags import FacetChoices

KindOption = Annotated[
    str | None, typer.Option("--kind", help="Project kind, for example rest-api.")
]
FrameworkOption = Annotated[
    str | None, typer.Option("--framework", help="Framework, for example fastapi.")
]
DbOption = Annotated[str | None, typer.Option("--db", help="Datastore, for example mongodb.")]
OrmOption = Annotated[str | None, typer.Option("--orm", help="ORM or ODM, for example beanie.")]
PackagingOption = Annotated[
    str | None, typer.Option("--packaging", help="Packaging tool. Default: uv.")
]
LintOption = Annotated[
    str | None, typer.Option("--lint", help="Linter and formatter. Default: ruff.")
]
TypecheckOption = Annotated[
    str | None, typer.Option("--typecheck", help="Type checker, or 'none'. Default: mypy.")
]
TestOption = Annotated[str | None, typer.Option("--test", help="Test framework. Default: pytest.")]
AgentOption = Annotated[
    list[str] | None,
    typer.Option("--agent", "-a", help="Target agent; repeat for several. Default: all."),
]
DryRunOption = Annotated[
    bool, typer.Option("--dry-run", help="Print the files instead of writing them.")
]


def choices_from_options(
    *,
    kind: str | None,
    framework: str | None,
    db: str | None,
    orm: str | None,
    packaging: str | None,
    lint: str | None,
    typecheck: str | None,
    test: str | None,
    agent: list[str] | None,
) -> FacetChoices:
    """Collect the facet options of a command into ``FacetChoices``."""
    return FacetChoices(
        kind=kind,
        framework=framework,
        datastore=db,
        orm=orm,
        packaging=packaging,
        lint=lint,
        typecheck=typecheck,
        test=test,
        agents=tuple(agent or ()),
    )
