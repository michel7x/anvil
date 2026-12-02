"""Emit Claude Code files: ``CLAUDE.md``, ``.claude/rules/``, and ``.claude/skills/``."""

from pathlib import PurePosixPath

from anvil.emitters.base import GENERATED_NOTE, OutputFile, document, frontmatter, skill_file
from anvil.model.context import ContextModel

RULES_DIR = ".claude/rules"
SKILLS_DIR = ".claude/skills"


def emit(model: ContextModel) -> list[OutputFile]:
    """Return ``CLAUDE.md`` (importing ``AGENTS.md``), one rule file per rule, and skills."""
    notes = [f"- Rules in `{RULES_DIR}/` load automatically for matching files."]
    if model.skills:
        names = ", ".join(f"`/{s.id}`" for s in model.skills)
        notes.append(f"- Skills in `{SKILLS_DIR}/`: {names}.")
    files = [
        OutputFile(
            PurePosixPath("CLAUDE.md"),
            document(GENERATED_NOTE, "@AGENTS.md", "## Claude Code\n\n" + "\n".join(notes)),
        )
    ]
    for rule in model.rules:
        head = frontmatter([("description", rule.description), ("paths", rule.scope)])
        files.append(
            OutputFile(PurePosixPath(RULES_DIR, f"{rule.id}.md"), document(head, rule.body))
        )
    files.extend(skill_file(SKILLS_DIR, skill) for skill in model.skills)
    return files
