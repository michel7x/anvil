"""Emit GitHub Copilot files: instructions, path-scoped instructions, and skills."""

from pathlib import PurePosixPath

from anvil.emitters.base import (
    GENERATED_NOTE,
    OutputFile,
    commands_section,
    conventions_section,
    document,
    frontmatter,
    skill_file,
    stack_section,
)
from anvil.model.context import ContextModel

INSTRUCTIONS_DIR = ".github/instructions"
SKILLS_DIR = ".github/skills"


def emit(model: ContextModel) -> list[OutputFile]:
    """Return ``copilot-instructions.md`` with the shared context inline, plus scoped files.

    Copilot instructions cannot import other files, so the commands and
    conventions are rendered here as well as in ``AGENTS.md``.
    """
    files = [
        OutputFile(
            PurePosixPath(".github/copilot-instructions.md"),
            document(
                GENERATED_NOTE,
                f"# {model.project_name}",
                stack_section(model),
                commands_section(model),
                conventions_section(model),
            ),
        )
    ]
    for rule in model.rules:
        head = frontmatter([("description", rule.description), ("applyTo", ",".join(rule.scope))])
        path = PurePosixPath(INSTRUCTIONS_DIR, f"{rule.id}.instructions.md")
        files.append(OutputFile(path, document(head, rule.body)))
    files.extend(skill_file(SKILLS_DIR, skill) for skill in model.skills)
    return files
