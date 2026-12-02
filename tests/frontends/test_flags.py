import pytest

from anvil.errors import ResolveError
from anvil.frontends.flags import FacetChoices, spec_from_flags


def test_unset_choices_use_default_toolchain_and_agents() -> None:
    spec = spec_from_flags("demo", FacetChoices())

    assert spec.facets == (
        "packaging/uv",
        "lint/ruff",
        "typecheck/mypy",
        "test/pytest",
        "agent/claude",
        "agent/copilot",
    )


def test_short_names_map_to_facet_ids() -> None:
    choices = FacetChoices(
        kind="rest-api", framework="FastAPI", datastore="mongodb", orm="beanie", agents=("claude",)
    )

    spec = spec_from_flags("demo", choices)

    assert spec.facets[-5:] == (
        "kind/rest-api",
        "framework/fastapi",
        "datastore/mongodb",
        "orm/beanie",
        "agent/claude",
    )


def test_none_leaves_toolchain_axis_unselected() -> None:
    spec = spec_from_flags("demo", FacetChoices(typecheck="none"))

    assert not any(f.startswith("typecheck/") for f in spec.facets)


def test_repeated_agents_are_deduplicated() -> None:
    spec = spec_from_flags("demo", FacetChoices(agents=("claude", "claude")))

    assert spec.facets.count("agent/claude") == 1


def test_overlay_keeps_set_fields_and_fills_unset_ones_from_base() -> None:
    flags = FacetChoices(framework="flask", agents=("claude",))
    detected = FacetChoices(framework="fastapi", datastore="mysql", agents=("copilot",))

    combined = flags.overlay(detected)

    assert combined == FacetChoices(framework="flask", datastore="mysql", agents=("claude",))


def test_overlay_takes_agents_from_base_when_unset() -> None:
    combined = FacetChoices().overlay(FacetChoices(agents=("copilot",)))

    assert combined.agents == ("copilot",)


@pytest.mark.parametrize(
    ("name", "choices", "message"),
    [
        (" ", FacetChoices(), "project name must not be empty"),
        ("demo", FacetChoices(framework="framework/fastapi"), "use a short name"),
        ("demo", FacetChoices(agents=("",)), "invalid agent"),
    ],
)
def test_invalid_input_is_rejected(name: str, choices: FacetChoices, message: str) -> None:
    with pytest.raises(ResolveError, match=message):
        spec_from_flags(name, choices)
