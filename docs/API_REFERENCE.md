# API reference

Protected endpoints require `Authorization: Bearer <token>`.

| Method | Path | Purpose |
|---|---|---|
| POST | `/api/eval/token` | Create an isolated evaluator profile/token |
| POST | `/api/auth/signup`, `/api/auth/login` | User authentication |
| GET/PUT | `/api/profile` | Read/update profile safety preferences |
| GET/POST/DELETE | `/api/addresses`, `/api/addresses/{id}` | Manage owned delivery addresses |
| POST | `/api/search` | Catalogue-backed safe search |
| GET | `/api/restaurants/{id}/menu` | Profile-aware menu |
| GET/POST/PATCH/DELETE | `/api/cart`, `/api/cart/items`, `/api/cart/items/{dish_id}` | Cart operations |
| POST | `/api/orders/preview` | Create expiring confirmation |
| POST | `/api/orders` | Place with confirmation ID |
| GET | `/api/orders`, `/api/orders/{id}` | History and tracking |
| GET | `/api/orders/{id}/events` | SSE order updates |
| POST | `/api/orders/{id}/cancel` | Cancel owned cancellable order |
| POST | `/api/chat` | Agent response with tool trace |
| GET | `/api/restaurants` | Open and closed venues in the user's city |
| POST | `/api/chat/stream` | NDJSON processing, tool and reply events |
| POST | `/api/trust` | Eight probes in a rolled-back transaction |

Public GETs include /, /health, /ready, /docs and /openapi.json. Signup, login and eval token creation are public. Protected routes use the signed Bearer token. Inspect X-Request-ID for correlation. Validation errors use HTTP 422, conflicts 409 and missing owned resources 404. A valid local chat fallback has HTTP 200 and provider=local-safe.

Chat accepts text and an optional confirmation_id. To approve a preview via chat, send “Yes, confirm” with its displayed ID. For totals over ₹2,000 follow the extra instruction with the same ID. REST and external MCP placement require high_value_confirmed=true above this threshold.

MCP exposes the same commerce operations through `/mcp`; see `docs/MCP_SETUP.md` for the protocol flow.
