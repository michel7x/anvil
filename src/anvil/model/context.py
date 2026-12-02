"""The context model: the agent-neutral intermediate representation emitters compile."""

from dataclasses import dataclass

SCHEMA_VERSION = 1
"""Version of the context model and of ``.anvil/spec.toml``."""


@dataclass(frozen=True, slots=True)
class Command:
    """A project command, such as ``test`` → ``uv run pytest``."""

    key: str
    run: str
    description: str


@dataclass(frozen=True, slots=True)
class Convention:
    """A project-wide rule, written as one checkable sentence."""

    text: str


@dataclass(frozen=True, slots=True)
class Rule:
    """A rule that applies to files matching ``scope`` globs."""

    id: str
    description: str
    scope: tuple[str, ...]
    body: str


@dataclass(frozen=True, slots=True)
class Skill:
    """A reusable workflow an agent can load on demand."""

    id: str
    description: str
    body: str


@dataclass(frozen=True, slots=True)
class ContextModel:
    """Everything an emitter needs to write the context files of one project."""

    project_name: str
    facets: tuple[str, ...]
    variables: tuple[tuple[str, str], ...]
    commands: tuple[Command, ...]
    conventions: tuple[Convention, ...]
    rules: tuple[Rule, ...]
    skills: tuple[Skill, ...]
