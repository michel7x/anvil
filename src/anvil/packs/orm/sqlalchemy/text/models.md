# SQLAlchemy models

- Declare models on one shared `DeclarativeBase` subclass. Type every column with `Mapped[...]`.
- Name tables explicitly with `__tablename__`, in plural snake case.
- Declare indexes and unique constraints on the model, so Alembic autogenerate picks them up.
- Load relationships explicitly (`selectinload`, `joinedload`) in queries. Never rely on lazy loading in a request path.
- Keep models free of HTTP concerns. Expose separate schemas for API requests and responses.
