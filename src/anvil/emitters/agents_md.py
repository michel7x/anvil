"""Emit ``AGENTS.md``: the shared, agent-neutral entry point."""

from pathlib import PurePosixPath

from anvil.emitters.base import (
    GENERATED_NOTE,
    OutputFile,
    commands_section,
    conventions_section,
    document,
    stack_section,
)
from anvil.model.context import ContextModel


def emit(model: ContextModel) -> list[OutputFile]:
    """Return ``AGENTS.md`` with the stack, commands, conventions, rules, and skills."""
    rules = ""
    if model.rules:
        rules = "\n".join(
            [
                "## Rules for specific files",
                "",
                *(
                    f"- **{r.id}** ({', '.join(f'`{g}`' for g in r.scope)}): {r.description}"
                    for r in model.rules
                ),
            ]
        )
    skills = ""
    if model.skills:
        skills = "\n".join(
            ["## Skills", "", *(f"- **{s.id}**: {s.description}" for s in model.skills)]
        )
    content = document(
        GENERATED_NOTE,
        f"# {model.project_name}",
        "Shared context for AI coding agents working in this project.",
        stack_section(model),
        commands_section(model),
        conventions_section(model),
        rules,
        skills,
    )
    return [OutputFile(PurePosixPath("AGENTS.md"), content)]
