"""Shared pytest fixtures. Keep fixtures small and composable."""

from collections.abc import Callable
from pathlib import Path

import pytest
import typer.rich_utils

from anvil.model.context import Command, ContextModel, Convention, Rule, Skill

type WritePack = Callable[[str, str], Path]


@pytest.fixture(autouse=True)
def plain_cli_output(monkeypatch: pytest.MonkeyPatch) -> None:
    """Render CLI output without ANSI styles, even when CI forces a terminal.

    Typer forces Rich terminal rendering when ``GITHUB_ACTIONS`` is set, which
    splits option names such as ``--kind`` with escape codes.
    """
    monkeypatch.setattr(typer.rich_utils, "FORCE_TERMINAL", False)


@pytest.fixture
def pack_root(tmp_path: Path) -> Path:
    """Return an empty pack root that already holds a minimal base pack."""
    root = tmp_path / "packs"
    (root / "python").mkdir(parents=True)
    (root / "python" / "pack.toml").write_text('id = "python"\n', encoding="utf-8")
    return root


@pytest.fixture
def write_pack(pack_root: Path) -> WritePack:
    """Return a function that writes ``pack.toml`` for a facet and returns its directory."""

    def write(facet_id: str, toml: str) -> Path:
        directory = pack_root.joinpath(*facet_id.split("/"))
        directory.mkdir(parents=True, exist_ok=True)
        (directory / "pack.toml").write_text(f'id = "{facet_id}"\n{toml}', encoding="utf-8")
        return directory

    return write


@pytest.fixture
def model() -> ContextModel:
    """Return a context model with one record of each kind."""
    return ContextModel(
        project_name="shop-api",
        facets=("python", "framework/fastapi", "agent/claude"),
        variables=(("run", "uv run"),),
        commands=(Command("test", "uv run pytest", "Run tests"),),
        conventions=(Convention("Annotate every function."),),
        rules=(
            Rule("routers", "Router rules", ("src/**/routers/*.py", "src/api/*.py"), "Thin.\n"),
        ),
        skills=(Skill("add-endpoint", "Add an endpoint", "1. Add a route.\n"),),
    )


@pytest.fixture
def empty_model() -> ContextModel:
    """Return a context model with no records."""
    return ContextModel("bare", ("python",), (), (), (), (), ())
