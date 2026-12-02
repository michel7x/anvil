from collections.abc import Mapping
from pathlib import Path

import pytest

from anvil.frontends.detect import detect
from anvil.frontends.flags import FacetChoices, spec_from_flags
from anvil.model.packs import Pack, load_registry
from anvil.pipeline import compile_spec

V1_PACKS = [
    "python",
    "packaging/poetry",
    "packaging/uv",
    "lint/ruff",
    "typecheck/mypy",
    "typecheck/pyright",
    "test/pytest",
    "kind/rest-api",
    "framework/fastapi",
    "framework/flask",
    "datastore/mongodb",
    "datastore/mysql",
    "orm/beanie",
    "orm/sqlalchemy",
    "agent/claude",
    "agent/copilot",
]

PROJECT_2 = FacetChoices(
    kind="rest-api",
    framework="flask",
    datastore="mysql",
    orm="sqlalchemy",
    packaging="poetry",
    typecheck="pyright",
)


@pytest.fixture(scope="module")
def registry() -> Mapping[str, Pack]:
    return load_registry()


@pytest.fixture(scope="module")
def project_1(registry: Mapping[str, Pack]) -> dict[str, str]:
    spec = spec_from_flags(
        "shop-api",
        FacetChoices(kind="rest-api", framework="fastapi", datastore="mongodb", orm="beanie"),
    )
    return {f.path.as_posix(): f.content for f in compile_spec(spec, registry)}


def test_builtin_registry_holds_v1_packs(registry: Mapping[str, Pack]) -> None:
    assert list(registry) == V1_PACKS


def test_project_1_produces_expected_files(project_1: dict[str, str]) -> None:
    assert sorted(project_1) == [
        ".anvil/spec.toml",
        ".claude/rules/api.md",
        ".claude/rules/beanie-documents.md",
        ".claude/rules/fastapi-routers.md",
        ".claude/rules/packaging.md",
        ".claude/rules/python.md",
        ".claude/rules/tests.md",
        ".claude/skills/add-dependency/SKILL.md",
        ".claude/skills/add-endpoint/SKILL.md",
        ".claude/skills/write-tests/SKILL.md",
        ".github/copilot-instructions.md",
        ".github/instructions/api.instructions.md",
        ".github/instructions/beanie-documents.instructions.md",
        ".github/instructions/fastapi-routers.instructions.md",
        ".github/instructions/packaging.instructions.md",
        ".github/instructions/python.instructions.md",
        ".github/instructions/tests.instructions.md",
        ".github/skills/add-dependency/SKILL.md",
        ".github/skills/add-endpoint/SKILL.md",
        ".github/skills/write-tests/SKILL.md",
        "AGENTS.md",
        "CLAUDE.md",
    ]


@pytest.mark.parametrize(
    "expected",
    [
        "| Run tests | `uv run pytest` |",
        "| Run the API locally (auto-reload) | `uv run fastapi dev src/shop_api/main.py` |",
        "| Type-check | `uv run mypy` |",
        "`src/shop_api/`",
        "`MONGODB_URI`",
        "`init_beanie` in the FastAPI lifespan handler",
    ],
)
def test_project_1_agents_md_has_resolved_content(project_1: dict[str, str], expected: str) -> None:
    assert expected in project_1["AGENTS.md"]


def test_project_1_has_no_unresolved_placeholders(project_1: dict[str, str]) -> None:
    for path, content in project_1.items():
        assert "$run" not in content, path
        assert "$package_name" not in content, path
        assert "$app_path" not in content, path


def test_beanie_fastapi_convention_is_skipped_without_fastapi(
    registry: Mapping[str, Pack],
) -> None:
    spec = spec_from_flags(
        "store", FacetChoices(kind="rest-api", datastore="mongodb", orm="beanie")
    )

    files = {f.path.as_posix(): f.content for f in compile_spec(spec, registry)}

    assert "init_beanie" not in files["AGENTS.md"]


@pytest.fixture(scope="module")
def project_2(registry: Mapping[str, Pack]) -> dict[str, str]:
    spec = spec_from_flags("project-2", PROJECT_2)
    return {f.path.as_posix(): f.content for f in compile_spec(spec, registry)}


@pytest.mark.parametrize(
    "expected",
    [
        "| Install / sync dependencies | `poetry install` |",
        "| Run tests | `poetry run pytest` |",
        "| Type-check | `poetry run pyright` |",
        "| Run the API locally (auto-reload) | `poetry run flask --app project_2 run --debug` |",
        "`create_app()` factory in `src/project_2/__init__.py`",
        "`DATABASE_URL`",
        "remove it in `teardown_appcontext`",
        "`poetry run alembic revision --autogenerate`",
    ],
)
def test_project_2_agents_md_has_resolved_content(project_2: dict[str, str], expected: str) -> None:
    assert expected in project_2["AGENTS.md"]


def test_project_2_has_flask_and_sqlalchemy_rules(project_2: dict[str, str]) -> None:
    assert ".claude/rules/flask-blueprints.md" in project_2
    assert ".github/instructions/sqlalchemy-models.instructions.md" in project_2
    assert "poetry add --group dev <pkg>" in project_2[".claude/skills/add-dependency/SKILL.md"]


def test_project_2_has_no_unresolved_placeholders(project_2: dict[str, str]) -> None:
    for path, content in project_2.items():
        assert "$run" not in content, path
        assert "$package_name" not in content, path


def test_detect_on_project_2_repo_yields_project_2_facets(
    tmp_path: Path, registry: Mapping[str, Pack]
) -> None:
    (tmp_path / "pyproject.toml").write_text(
        '[tool.poetry]\nname = "project-2"\n'
        '[tool.poetry.dependencies]\npython = "^3.14"\nflask = "^3"\n'
        'PyMySQL = "*"\nSQLAlchemy = "^2"\n'
        '[tool.poetry.group.dev.dependencies]\npytest = "*"\nruff = "*"\n'
        "[tool.pyright]\n",
        encoding="utf-8",
    )
    (tmp_path / "poetry.lock").write_text("", encoding="utf-8")

    detection = detect(tmp_path, registry)

    assert detection.name == "project-2"
    assert detection.choices == FacetChoices(
        kind="rest-api",
        framework="flask",
        datastore="mysql",
        orm="sqlalchemy",
        packaging="poetry",
        lint="ruff",
        typecheck="pyright",
        test="pytest",
    )
