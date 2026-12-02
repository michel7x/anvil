# Add an endpoint

1. Define the request and response Pydantic models.
2. Add or extend the service function that holds the logic. It must not depend on FastAPI.
3. Add the route to the resource's router, with `response_model` and `status_code`.
4. Write tests with `fastapi.testclient.TestClient` for the success and error responses. Override dependencies with `app.dependency_overrides`.
5. Run `$run pytest`, then check the schema at `/docs` with `$run fastapi dev $app_path`.
