from anvil.emitters import claude
from anvil.model.context import ContextModel


def _by_path(model: ContextModel) -> dict[str, str]:
    return {f.path.as_posix(): f.content for f in claude.emit(model)}


def test_claude_emits_entry_point_rules_and_skills(model: ContextModel) -> None:
    files = _by_path(model)

    assert sorted(files) == [
        ".claude/rules/routers.md",
        ".claude/skills/add-endpoint/SKILL.md",
        "CLAUDE.md",
    ]


def test_claude_md_imports_agents_md_and_names_skills(model: ContextModel) -> None:
    content = _by_path(model)["CLAUDE.md"]

    assert "\n@AGENTS.md\n" in content
    assert "`/add-endpoint`" in content


def test_rule_file_has_paths_frontmatter_and_body(model: ContextModel) -> None:
    content = _by_path(model)[".claude/rules/routers.md"]

    assert content == (
        "---\n"
        'description: "Router rules"\n'
        "paths:\n"
        '  - "src/**/routers/*.py"\n'
        '  - "src/api/*.py"\n'
        "---\n"
        "\n"
        "Thin.\n"
    )


def test_skill_file_has_name_and_description(model: ContextModel) -> None:
    content = _by_path(model)[".claude/skills/add-endpoint/SKILL.md"]

    assert content.startswith('---\nname: "add-endpoint"\ndescription: "Add an endpoint"\n---\n')


def test_claude_md_without_skills_omits_skill_line(empty_model: ContextModel) -> None:
    content = _by_path(empty_model)["CLAUDE.md"]

    assert ".claude/skills" not in content
