import tomllib
from pathlib import Path, PurePosixPath

import pytest

from anvil import specfile
from anvil.emitters.base import OutputFile
from anvil.errors import SpecFileError
from anvil.model.context import ContextModel
from anvil.model.spec import ProjectSpec

OUTPUTS = [
    OutputFile(PurePosixPath("AGENTS.md"), "agents\n"),
    OutputFile(PurePosixPath(".claude/rules/a.md"), "rule\n"),
]


def _write(target: Path, content: str) -> None:
    path = target.joinpath(*specfile.SPEC_PATH.parts)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def test_render_records_name_facets_vars_and_hashes(model: ContextModel) -> None:
    rendered = specfile.render(model, OUTPUTS)
    data = tomllib.loads(rendered.content)

    assert rendered.path == specfile.SPEC_PATH
    assert data["schema_version"] == 1
    assert data["name"] == "shop-api"
    assert data["facets"] == ["python", "framework/fastapi", "agent/claude"]
    assert data["vars"] == {"run": "uv run"}
    assert data["files"] == {
        ".claude/rules/a.md": specfile.digest("rule\n"),
        "AGENTS.md": specfile.digest("agents\n"),
    }


def test_render_does_not_hash_the_spec_file_itself(model: ContextModel) -> None:
    previous = OutputFile(specfile.SPEC_PATH, "old\n")

    data = tomllib.loads(specfile.render(model, [*OUTPUTS, previous]).content)

    assert ".anvil/spec.toml" not in data["files"]


def test_read_round_trips_render(tmp_path: Path, model: ContextModel) -> None:
    _write(tmp_path, specfile.render(model, OUTPUTS).content)

    parsed = specfile.read(tmp_path)

    assert parsed.spec == ProjectSpec("shop-api", ("framework/fastapi", "agent/claude"))
    assert parsed.hashes["AGENTS.md"] == specfile.digest("agents\n")


def test_read_without_files_table_has_no_hashes(tmp_path: Path) -> None:
    _write(tmp_path, 'schema_version = 1\nname = "demo"\nfacets = ["python"]\n')

    assert specfile.read(tmp_path).hashes == {}


@pytest.mark.parametrize(
    ("content", "message"),
    [
        ("this is = not toml", "invalid TOML"),
        ('schema_version = 9\nname = "d"\nfacets = []\n', "schema_version 9 is not supported"),
        ("schema_version = 1\nname = 1\nfacets = []\n", "'name' must be a string"),
        ('schema_version = 1\nname = "d"\nfacets = "python"\n', "'facets' must be a list"),
        ('schema_version = 1\nname = "d"\nfacets = []\nfiles = 1\n', "must map paths to hashes"),
    ],
)
def test_read_rejects_malformed_spec_files(tmp_path: Path, content: str, message: str) -> None:
    _write(tmp_path, content)

    with pytest.raises(SpecFileError, match=message):
        specfile.read(tmp_path)


def test_read_missing_spec_file_points_to_init(tmp_path: Path) -> None:
    with pytest.raises(SpecFileError, match="run `anvil init` or `anvil new` first"):
        specfile.read(tmp_path)
