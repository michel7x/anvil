from collections.abc import Mapping
from pathlib import Path

import pytest

from anvil.errors import ResolveError
from anvil.model.packs import Pack, load_registry
from anvil.model.resolve import resolve
from anvil.model.spec import ProjectSpec
from conftest import WritePack


@pytest.fixture
def registry(pack_root: Path, write_pack: WritePack) -> Mapping[str, Pack]:
    write_pack("kind/rest-api", "")
    write_pack("kind/cli", "")
    write_pack("framework/fastapi", 'requires = ["kind/rest-api"]\n')
    write_pack("datastore/mongodb", "")
    write_pack("datastore/mysql", "")
    write_pack("orm/beanie", 'requires_any = ["datastore/mongodb"]\n')
    write_pack("agent/claude", "")
    write_pack("agent/copilot", 'conflicts = ["kind/cli"]\n')
    return load_registry(pack_root)


def test_resolve_returns_base_and_selected_packs_in_precedence_order(
    registry: Mapping[str, Pack],
) -> None:
    spec = ProjectSpec("demo", ("agent/claude", "framework/fastapi", "kind/rest-api"))

    packs = resolve(spec, registry)

    assert [p.id for p in packs] == ["python", "kind/rest-api", "framework/fastapi", "agent/claude"]


def test_resolve_accepts_several_agents(registry: Mapping[str, Pack]) -> None:
    spec = ProjectSpec("demo", ("agent/claude", "agent/copilot"))

    packs = resolve(spec, registry)

    assert [p.id for p in packs] == ["python", "agent/claude", "agent/copilot"]


@pytest.mark.parametrize(
    ("facets", "message"),
    [
        (("framework/django",), "unknown framework 'django'; choose one of: fastapi"),
        (("tooling/nox",), "unknown facet 'tooling/nox'"),
        (("datastore/mongodb", "datastore/mysql"), "choose one datastore"),
        (("framework/fastapi",), "framework/fastapi requires kind/rest-api"),
        (("orm/beanie", "datastore/mysql"), "orm/beanie requires one of: datastore/mongodb"),
        (("kind/cli", "agent/copilot"), "agent/copilot conflicts with kind/cli"),
    ],
)
def test_resolve_rejects_invalid_selections(
    registry: Mapping[str, Pack], facets: tuple[str, ...], message: str
) -> None:
    with pytest.raises(ResolveError, match=message):
        resolve(ProjectSpec("demo", facets), registry)
