# Flask blueprints

- One `Blueprint` per resource, with a `url_prefix` that includes the API version (`/v1/orders`).
- Keep view functions thin: validate the request, call a service function, and return `jsonify(...)` with an explicit status code.
- Register error handlers on the app with `@app.errorhandler`, so every error uses the same JSON shape.
- Use `flask.current_app` and `flask.g` inside requests. Never import the app object.
