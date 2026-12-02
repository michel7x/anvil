"""Merge resolved packs into one context model."""

from collections.abc import Sequence
from string import Template

from anvil.errors import MergeError
from anvil.model.context import Command, ContextModel, Convention, Rule, Skill
from anvil.model.packs import Pack
from anvil.model.spec import ProjectSpec, package_name


def build_model(spec: ProjectSpec, packs: Sequence[Pack]) -> ContextModel:
    """Merge ``packs`` (in precedence order) into the context model for ``spec``.

    - Variables merge in order; a later pack overrides an earlier one. A variable
      value may use variables defined before it, such as ``$package_name``.
    - A record whose ``when`` facets are not all selected is skipped.
    - Commands are keyed: ``unique`` fails on a duplicate key, ``override``
      replaces the earlier command. Conventions append. Rule and skill ids are unique.
    - ``$var`` placeholders are substituted in commands, conventions, and bodies.

    Raises:
        MergeError: A duplicate key or id, or a placeholder with no variable.
    """
    selected = frozenset(spec.all_facets)
    variables: dict[str, str] = {
        "project_name": spec.name,
        "package_name": package_name(spec.name),
    }
    for pack in packs:
        for name, value in pack.variables:
            variables[name] = _substitute(value, variables, pack.id)

    commands: dict[str, Command] = {}
    conventions: list[Convention] = []
    rules: dict[str, Rule] = {}
    skills: dict[str, Skill] = {}

    for pack in packs:

        def sub(text: str, pack: Pack = pack) -> str:
            return _substitute(text, variables, pack.id)

        for command in pack.commands:
            if not selected.issuperset(command.when):
                continue
            if command.key in commands and command.policy != "override":
                raise MergeError(
                    f"{pack.id}: command {command.key!r} is already defined; "
                    'set policy = "override" to replace it'
                )
            commands[command.key] = Command(command.key, sub(command.run), command.description)
        for convention in pack.conventions:
            if selected.issuperset(convention.when):
                conventions.append(Convention(sub(convention.text)))
        for rule in pack.rules:
            if selected.issuperset(rule.when):
                _add_unique(rules, rule.id, "rule", pack.id)
                rules[rule.id] = Rule(rule.id, rule.description, rule.scope, sub(rule.body))
        for skill in pack.skills:
            if selected.issuperset(skill.when):
                _add_unique(skills, skill.id, "skill", pack.id)
                skills[skill.id] = Skill(skill.id, skill.description, sub(skill.body))

    return ContextModel(
        project_name=spec.name,
        facets=tuple(p.id for p in packs),
        variables=tuple(sorted(variables.items())),
        commands=tuple(commands.values()),
        conventions=tuple(conventions),
        rules=tuple(rules.values()),
        skills=tuple(skills.values()),
    )


def _add_unique(
    existing: dict[str, Rule] | dict[str, Skill], key: str, kind: str, pack: str
) -> None:
    if key in existing:
        raise MergeError(f"{pack}: {kind} id {key!r} is already defined by another pack")


def _substitute(text: str, variables: dict[str, str], pack_id: str) -> str:
    try:
        return Template(text).substitute(variables)
    except KeyError as err:
        raise MergeError(f"{pack_id}: unknown variable ${err.args[0]}") from err
    except ValueError as err:
        raise MergeError(
            f"{pack_id}: invalid placeholder ({err}); write a literal $ as $$"
        ) from err
