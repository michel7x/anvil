# Beanie documents

- One `Document` subclass per collection. Set the collection `name` and `indexes` in `class Settings`.
- Keep documents free of HTTP concerns. Expose separate Pydantic models for API requests and responses.
- Register every document class in the single `init_beanie(document_models=[...])` call.
- Use `Link` only when the related document is read together with its parent. Otherwise store the id.
