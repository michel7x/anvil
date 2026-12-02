# API rules

- Keep handlers thin: parse the request, call a service function, and map the result to a response.
- Put business logic in service modules that know nothing about HTTP.
- Name resources with plural nouns (`/v1/orders/{order_id}`). Use HTTP methods for actions.
- Return `201` with the created resource for `POST`, and `204` for a successful `DELETE`.
- Paginate list endpoints. Never return an unbounded collection.
- Never leak internal errors or stack traces in a response. Log them, and return a generic error.
