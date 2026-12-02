from pathlib import Path

import pytest

from anvil.errors import MergeError
from anvil.model.context import Command, Convention
from anvil.model.merge import build_model
from anvil.model.packs import load_registry
from anvil.model.resolve import resolve
from anvil.model.spec import ProjectSpec
from conftest import WritePack

_RULE = '[[rule]]\nid = "r"\ndescription = "d"\nscope = ["*"]\nbody = "s.md"\n'


def test_build_model_substitutes_variables_from_all_packs(
    pack_root: Path, write_pack: WritePack
) -> None:
    write_pack("packaging/uv", '[vars]\nrun = "uv run"\n')
    write_pack(
        "test/pytest",
        '[[command]]\nkey = "test"\nrun = "$run pytest"\ndescription = "Run tests"\n',
    )
    spec = ProjectSpec("demo", ("packaging/uv", "test/pytest"))

    model = build_model(spec, resolve(spec, load_registry(pack_root)))

    assert model.commands == (Command("test", "uv run pytest", "Run tests"),)


def test_build_model_provides_builtin_variables(pack_root: Path, write_pack: WritePack) -> None:
    write_pack("kind/cli", '[[convention]]\ntext = "Package: $package_name ($project_name)"\n')
    spec = ProjectSpec("Shop-API", ("kind/cli",))

    model = build_model(spec, resolve(spec, load_registry(pack_root)))

    assert model.conventions == (Convention("Package: shop_api (Shop-API)"),)


def test_later_pack_overrides_command_with_override_policy(
    pack_root: Path, write_pack: WritePack
) -> None:
    write_pack("kind/rest-api", '[[command]]\nkey = "run"\nrun = "serve"\n')
    write_pack(
        "framework/fastapi",
        'requires = ["kind/rest-api"]\n'
        '[[command]]\nkey = "run"\nrun = "fastapi dev"\npolicy = "override"\n',
    )
    spec = ProjectSpec("demo", ("kind/rest-api", "framework/fastapi"))

    model = build_model(spec, resolve(spec, load_registry(pack_root)))

    assert [c.run for c in model.commands] == ["fastapi dev"]


def test_records_with_unmet_when_are_skipped(pack_root: Path, write_pack: WritePack) -> None:
    write_pack("datastore/mongodb", "")
    write_pack(
        "orm/beanie",
        '[[convention]]\ntext = "always"\n'
        '[[convention]]\ntext = "with fastapi"\nwhen = ["framework/fastapi"]\n',
    )
    spec = ProjectSpec("demo", ("datastore/mongodb", "orm/beanie"))

    model = build_model(spec, resolve(spec, load_registry(pack_root)))

    assert model.conventions == (Convention("always"),)


def test_model_lists_facets_and_variables(pack_root: Path, write_pack: WritePack) -> None:
    write_pack("kind/cli", '[vars]\nentry = "main"\n')
    spec = ProjectSpec("demo", ("kind/cli",))

    model = build_model(spec, resolve(spec, load_registry(pack_root)))

    assert model.facets == ("python", "kind/cli")
    assert ("entry", "main") in model.variables


def test_escaped_dollar_stays_literal(pack_root: Path, write_pack: WritePack) -> None:
    write_pack("kind/cli", '[[convention]]\ntext = "Read $$HOME"\n')
    spec = ProjectSpec("demo", ("kind/cli",))

    model = build_model(spec, resolve(spec, load_registry(pack_root)))

    assert model.conventions == (Convention("Read $HOME"),)


@pytest.mark.parametrize(
    ("packs", "message"),
    [
        (
            {
                "kind/rest-api": '[[command]]\nkey = "run"\nrun = "a"\n',
                "framework/fastapi": '[[command]]\nkey = "run"\nrun = "b"\n',
            },
            "command 'run' is already defined",
        ),
        (
            {
                "kind/rest-api": '[[skill]]\nid = "s"\ndescription = "d"\nbody = "s.md"\n',
                "framework/fastapi": '[[skill]]\nid = "s"\ndescription = "d"\nbody = "s.md"\n',
            },
            "skill id 's' is already defined",
        ),
        (
            {
                "kind/rest-api": _RULE,
                "framework/fastapi": _RULE,
            },
            "rule id 'r' is already defined",
        ),
        ({"kind/rest-api": '[[convention]]\ntext = "$missing"\n'}, r"unknown variable \$missing"),
        ({"kind/rest-api": '[[convention]]\ntext = "costs $5"\n'}, "write a literal"),
    ],
)
def test_build_model_rejects_conflicts_and_bad_placeholders(
    pack_root: Path, write_pack: WritePack, packs: dict[str, str], message: str
) -> None:
    for facet_id, toml in packs.items():
        directory = write_pack(facet_id, toml)
        (directory / "s.md").write_text("body\n", encoding="utf-8")
    spec = ProjectSpec("demo", tuple(packs))

    with pytest.raises(MergeError, match=message):
        build_model(spec, resolve(spec, load_registry(pack_root)))
