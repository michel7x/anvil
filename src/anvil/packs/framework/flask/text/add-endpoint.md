# Add an endpoint

1. Define the request schema and validate the body against it.
2. Add or extend the service function that holds the logic. It must not depend on Flask.
3. Add the route to the resource's blueprint, with an explicit status code for each response.
4. Write tests with `app.test_client()` from a `create_app()` fixture, covering the success and error responses.
5. Run the test suite, then try the endpoint with `$run flask --app $package_name run --debug`.
