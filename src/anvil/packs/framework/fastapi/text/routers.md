# FastAPI routers

- Create one `APIRouter` per resource, with a `prefix` and `tags`, and include it in the app in `$app_path`.
- Give every route a `response_model`, an explicit `status_code`, and a short docstring (it becomes the OpenAPI description).
- Raise `HTTPException` only in the router layer. Services raise domain exceptions that the router maps.
- Get dependencies from `Depends(...)`. Override them in tests with `app.dependency_overrides`.
