from anvil.emitters import copilot
from anvil.model.context import ContextModel


def _by_path(model: ContextModel) -> dict[str, str]:
    return {f.path.as_posix(): f.content for f in copilot.emit(model)}


def test_copilot_emits_instructions_scoped_files_and_skills(model: ContextModel) -> None:
    files = _by_path(model)

    assert sorted(files) == [
        ".github/copilot-instructions.md",
        ".github/instructions/routers.instructions.md",
        ".github/skills/add-endpoint/SKILL.md",
    ]


def test_copilot_instructions_inline_commands_and_conventions(model: ContextModel) -> None:
    content = _by_path(model)[".github/copilot-instructions.md"]

    assert "| Run tests | `uv run pytest` |" in content
    assert "- Annotate every function." in content


def test_scoped_instructions_use_comma_joined_apply_to(model: ContextModel) -> None:
    content = _by_path(model)[".github/instructions/routers.instructions.md"]

    assert 'applyTo: "src/**/routers/*.py,src/api/*.py"\n' in content
    assert content.endswith("\nThin.\n")
