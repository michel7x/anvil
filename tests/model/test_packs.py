from pathlib import Path

import pytest

from anvil.errors import PackError
from anvil.model.packs import load_pack, load_registry
from conftest import WritePack


def test_load_registry_keys_packs_by_facet_id_in_precedence_order(
    pack_root: Path, write_pack: WritePack
) -> None:
    write_pack("framework/fastapi", "")
    write_pack("kind/rest-api", "")

    registry = load_registry(pack_root)

    assert list(registry) == ["python", "kind/rest-api", "framework/fastapi"]


def test_load_registry_without_base_pack_fails(tmp_path: Path) -> None:
    (tmp_path / "kind" / "cli").mkdir(parents=True)
    (tmp_path / "kind" / "cli" / "pack.toml").write_text('id = "kind/cli"\n', encoding="utf-8")

    with pytest.raises(PackError, match="base pack 'python' is missing"):
        load_registry(tmp_path)


def test_load_pack_reads_records_and_bodies(write_pack: WritePack) -> None:
    directory = write_pack(
        "framework/fastapi",
        """
description = "FastAPI"
requires = ["kind/rest-api"]
conflicts = ["framework/flask"]
detect = ["fastapi"]

[vars]
app_module = "app.main:app"

[[command]]
key = "run"
run = "$run fastapi dev $app_module"
policy = "override"

[[convention]]
text = "Use dependency injection."
when = ["datastore/mongodb"]

[[rule]]
id = "routers"
description = "Router rules"
scope = ["src/**/routers/**/*.py"]
body = "text/routers.md"

[[skill]]
id = "add-endpoint"
description = "Add an endpoint"
body = "text/add-endpoint.md"
""",
    )
    (directory / "text").mkdir()
    (directory / "text" / "routers.md").write_text("Keep routers thin.\n", encoding="utf-8")
    (directory / "text" / "add-endpoint.md").write_text("1. Add a route.\n", encoding="utf-8")

    pack = load_pack(directory, "framework/fastapi")

    assert pack.axis == "framework"
    assert pack.requires == ("kind/rest-api",)
    assert pack.variables == (("app_module", "app.main:app"),)
    assert pack.commands[0].policy == "override"
    assert pack.conventions[0].when == ("datastore/mongodb",)
    assert pack.rules[0].body == "Keep routers thin.\n"
    assert pack.skills[0].body == "1. Add a route.\n"


@pytest.mark.parametrize(
    ("facet_id", "toml", "message"),
    [
        ("kind/cli", "id_typo = 1\n", "unknown key"),
        ("kind/cli", "requires = 'python'\n", "'requires' must be a list of strings"),
        ("kind/cli", "[[command]]\nrun = 'x'\n", "'key' is required"),
        ("kind/cli", "[[command]]\nkey = 'a'\nrun = 'b'\npolicy = 'merge'\n", "policy"),
        ("kind/cli", "[[command]]\nkey = 'a'\nrun = 'b'\nextra = 1\n", r"\[\[command\]\]"),
        ("kind/cli", "[vars]\nport = 8000\n", "var 'port' must be a string"),
        ("kind/cli", "vars = 1\n", "'vars' must be a table"),
        ("kind/cli", "command = 1\n", r"array of tables"),
        ("kind/cli", "requires = ['framework/fastapi']\n", "lower precedence"),
        ("tooling/nox", "", "unknown axis 'tooling'"),
        (
            "kind/cli",
            "[[rule]]\nid = 'r'\ndescription = 'd'\nscope = []\nbody = 'b.md'\n",
            "at least one scope glob",
        ),
        (
            "kind/cli",
            "[[skill]]\nid = 's'\ndescription = 'd'\nbody = 'missing.md'\n",
            "body file 'missing.md' not found",
        ),
        (
            "kind/cli",
            "[[skill]]\nid = 's'\ndescription = 'd'\nbody = '../escape.md'\n",
            "must stay inside the pack",
        ),
        ("kind/cli", "this is = not toml\n", "invalid TOML"),
    ],
)
def test_load_pack_rejects_invalid_packs(
    write_pack: WritePack, facet_id: str, toml: str, message: str
) -> None:
    directory = write_pack(facet_id, toml)

    with pytest.raises(PackError, match=message):
        load_pack(directory, facet_id)


def test_load_pack_reads_detection_markers(write_pack: WritePack) -> None:
    directory = write_pack("packaging/uv", 'detect_files = ["uv.lock"]\ndetect_tools = ["uv"]\n')

    pack = load_pack(directory, "packaging/uv")

    assert (pack.detect_files, pack.detect_tools) == (("uv.lock",), ("uv",))


@pytest.mark.parametrize("key", ["detect_files", "detect_tools"])
def test_load_pack_rejects_non_list_markers(write_pack: WritePack, key: str) -> None:
    directory = write_pack("packaging/uv", f'{key} = "uv.lock"\n')

    with pytest.raises(PackError, match=f"'{key}' must be a list of strings"):
        load_pack(directory, "packaging/uv")


def test_load_pack_rejects_id_that_differs_from_directory(write_pack: WritePack) -> None:
    directory = write_pack("kind/cli", "")

    with pytest.raises(PackError, match="does not match its directory"):
        load_pack(directory, "kind/library")


def test_load_pack_rejects_extra_pack_on_python_axis(write_pack: WritePack) -> None:
    directory = write_pack("python/extras", "")

    with pytest.raises(PackError, match="holds only the base pack"):
        load_pack(directory, "python/extras")


def test_builtin_registry_loads() -> None:
    registry = load_registry()

    assert "python" in registry
