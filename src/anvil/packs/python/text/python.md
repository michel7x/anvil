# Python rules

- Annotate every parameter and return type.
- Model structured data with `@dataclass(frozen=True, slots=True)` or the project's model library. Don't pass bare dicts around.
- Import abstract types from `collections.abc` (`Iterable`, `Mapping`, `Callable`).
- Use one module-level `logger = logging.getLogger(__name__)`, with lazy formatting: `logger.info("x=%s", x)`.
- Catch the narrowest exception you can, and re-raise with `raise ... from err`.
- Avoid mutable default arguments and module-level mutable state.
- Use context managers (`with`) for files, connections, and locks.
- Keep entry points thin. Put logic in importable, testable modules.
