from collections.abc import Mapping
from pathlib import Path

import pytest

from anvil.errors import DetectError
from anvil.frontends.detect import dependency_names, detect, normalize
from anvil.frontends.flags import FacetChoices
from anvil.model.packs import Pack, load_registry
from conftest import WritePack


@pytest.fixture
def registry(pack_root: Path, write_pack: WritePack) -> Mapping[str, Pack]:
    write_pack("packaging/uv", 'detect_files = ["uv.lock"]\ndetect_tools = ["uv"]\n')
    write_pack("packaging/poetry", 'detect_files = ["poetry.lock"]\ndetect_tools = ["poetry"]\n')
    write_pack("typecheck/mypy", 'detect = ["mypy"]\ndetect_tools = ["mypy"]\n')
    write_pack("typecheck/pyright", 'detect_files = ["pyrightconfig.json"]\n')
    write_pack("kind/rest-api", "")
    write_pack("framework/fastapi", 'requires = ["kind/rest-api"]\ndetect = ["fastapi"]\n')
    write_pack("datastore/mysql", 'detect = ["PyMySQL"]\n')
    write_pack("orm/sqlalchemy", 'detect = ["sqlalchemy", "flask-sqlalchemy"]\n')
    return load_registry(pack_root)


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    path = tmp_path / "repo"
    path.mkdir()
    return path


def _pyproject(repo: Path, content: str) -> None:
    (repo / "pyproject.toml").write_text(content, encoding="utf-8")


@pytest.mark.parametrize(
    ("raw", "expected"),
    [("Flask_SQLAlchemy", "flask-sqlalchemy"), ("PyMySQL", "pymysql"), ("a.b--c", "a-b-c")],
)
def test_normalize_follows_pep_503(raw: str, expected: str) -> None:
    assert normalize(raw) == expected


def test_dependency_names_reads_every_declaration_table() -> None:
    pyproject: dict[str, object] = {
        "project": {
            "dependencies": ["fastapi>=0.110", "PyMySQL[rsa] ; python_version>'3'"],
            "optional-dependencies": {"orm": ["SQLAlchemy==2.0"]},
        },
        "dependency-groups": {"dev": ["mypy", {"include-group": "test"}]},
        "tool": {
            "poetry": {
                "dependencies": {"python": "^3.14", "flask": "^3"},
                "dev-dependencies": {"black": "*"},
                "group": {"test": {"dependencies": {"pytest": "*"}}},
            }
        },
    }

    names = dependency_names(pyproject)

    assert names == {"fastapi", "pymysql", "sqlalchemy", "mypy", "flask", "black", "pytest"}


def test_dependency_names_skips_malformed_entries() -> None:
    pyproject: dict[str, object] = {"project": {"dependencies": "fastapi"}, "tool": []}

    assert dependency_names(pyproject) == frozenset()


def test_detect_selects_one_facet_per_matching_axis(
    repo: Path, registry: Mapping[str, Pack]
) -> None:
    _pyproject(repo, '[project]\nname = "shop"\ndependencies = ["fastapi", "pymysql"]\n')
    (repo / "uv.lock").write_text("", encoding="utf-8")

    detection = detect(repo, registry)

    assert detection.name == "shop"
    assert detection.choices == FacetChoices(
        kind="rest-api", framework="fastapi", datastore="mysql", packaging="uv"
    )


@pytest.mark.parametrize(
    ("setup", "expected"),
    [
        ({"uv.lock": ""}, "packaging/uv: file uv.lock"),
        ({}, "framework/fastapi: dependency fastapi"),
        ({}, "kind/rest-api: required by framework/fastapi"),
    ],
)
def test_detect_evidence_lines(
    repo: Path, registry: Mapping[str, Pack], setup: dict[str, str], expected: str
) -> None:
    _pyproject(repo, '[project]\nname = "shop"\ndependencies = ["fastapi"]\n')
    for name, content in setup.items():
        (repo / name).write_text(content, encoding="utf-8")

    assert expected in detect(repo, registry).evidence


def test_detect_matches_tool_sections(repo: Path, registry: Mapping[str, Pack]) -> None:
    _pyproject(repo, '[project]\nname = "shop"\n[tool.poetry]\n[tool.mypy]\nstrict = true\n')

    detection = detect(repo, registry)

    assert detection.choices.packaging == "poetry"
    assert "typecheck/mypy: [tool.mypy] in pyproject.toml" in detection.evidence


def test_detect_without_markers_leaves_axes_unset(repo: Path, registry: Mapping[str, Pack]) -> None:
    _pyproject(repo, '[project]\nname = "plain"\n')

    assert detect(repo, registry).choices == FacetChoices()


def test_detect_fails_when_several_facets_match_one_axis(
    repo: Path, registry: Mapping[str, Pack]
) -> None:
    _pyproject(repo, '[project]\nname = "shop"\ndependencies = ["mypy"]\n')
    (repo / "pyrightconfig.json").write_text("{}", encoding="utf-8")

    with pytest.raises(DetectError, match=r"typecheck/mypy, typecheck/pyright\); pass --typecheck"):
        detect(repo, registry)


def test_detect_names_db_flag_for_datastore_ambiguity(
    pack_root: Path, write_pack: WritePack, repo: Path
) -> None:
    write_pack("datastore/mysql", 'detect = ["pymysql"]\n')
    write_pack("datastore/mongodb", 'detect = ["pymongo"]\n')
    _pyproject(repo, '[project]\nname = "x"\ndependencies = ["pymysql", "pymongo"]\n')

    with pytest.raises(DetectError, match="pass --db"):
        detect(repo, load_registry(pack_root))


@pytest.mark.parametrize(
    ("content", "expected"),
    [
        ('[project]\nname = "from-pep621"\n', "from-pep621"),
        ('[tool.poetry]\nname = "from-poetry"\n', "from-poetry"),
        ("[project]\n", "repo"),
    ],
)
def test_detect_name_fallbacks(
    repo: Path, registry: Mapping[str, Pack], content: str, expected: str
) -> None:
    _pyproject(repo, content)

    assert detect(repo, registry).name == expected


def test_detect_requires_pyproject(repo: Path, registry: Mapping[str, Pack]) -> None:
    with pytest.raises(DetectError, match=r"pyproject\.toml not found"):
        detect(repo, registry)


def test_detect_rejects_invalid_pyproject(repo: Path, registry: Mapping[str, Pack]) -> None:
    _pyproject(repo, "this is = not toml")

    with pytest.raises(DetectError, match="invalid TOML"):
        detect(repo, registry)


def test_detect_rejects_missing_directory(tmp_path: Path, registry: Mapping[str, Pack]) -> None:
    with pytest.raises(DetectError, match="is not a directory"):
        detect(tmp_path / "missing", registry)
