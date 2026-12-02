"""Project exceptions. Raise these from core logic; the CLI maps them to exit codes."""


class AnvilError(Exception):
    """Base class for all Anvil errors."""


class PackError(AnvilError):
    """A knowledge pack is missing, malformed, or inconsistent."""


class ResolveError(AnvilError):
    """The selected facets are unknown, incompatible, or incomplete."""


class MergeError(AnvilError):
    """Pack records conflict, or a variable cannot be substituted."""


class TargetExistsError(AnvilError):
    """The output directory exists and is not empty."""


class DetectError(AnvilError):
    """Facets cannot be detected from an existing repository."""


class SpecFileError(AnvilError):
    """``.anvil/spec.toml`` is missing or malformed."""


class SyncConflictError(AnvilError):
    """Files Anvil would change were edited by hand."""
