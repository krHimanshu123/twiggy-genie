# Architecture

```text
Next.js browser UI  ->  /commerce/* rewrite  ->  FastAPI REST
                                                  | chat
                                                  v
                                       agent + Gemini proposal
                                                  | official MCP client
External MCP client  ------------------------>  /mcp (FastMCP)
                                                  |
REST handlers and MCP tools  ---------------->  services.py
                                                  |
                                           SQLAlchemy
                                                  |
                                     PostgreSQL / local SQLite
```

## Boundaries

- `frontend/next.config.ts` proxies same-origin requests to the server-only API origin. The App Router UI lives in `frontend/app/`. Chat reads NDJSON events from `/api/chat/stream`. Tracking refreshes the authenticated order periodically. A separate SSE endpoint exposes `/api/orders/{id}/events`.
- `backend/app/main.py` provides request IDs, CORS, root links, liveness, database/catalogue readiness, authentication and the SDK route. Readiness requires 120 restaurants, 3,000 dishes and an MCP application. It does not call Gemini.
- `auth.py` verifies expiring HMAC-signed Bearer tokens. This is a compact custom format. Registered passwords use Argon2. Evaluator accounts have password login disabled. A request-scoped token supplies MCP identity. Tools open their own sessions and resolve the user again. Supplying an ID in a payload cannot select another account.
- `agent/service.py` combines native Gemini function proposals with saved preferences, temporary conversation state and explicit action rules. It calls the official SDK over HTTP. Tests can select direct transport. Production requires Streamable HTTP. The model receives bounded context and tool definitions. Restaurant descriptions are untrusted and excluded from the decision path.
- `mcp/server.py` registers eight functions with FastMCP. `mcp/contracts.py` defines typed structured results. MCP and REST share `services.py`. Host and Origin checks use configured domains plus loopback for internal calls.

## From selection to durable order

1. Search applies the user's saved and active constraints. The UI groups equivalent image and price entries for browsing and exposes the full catalogue per menu. Display labels do not replace official IDs or alter authoritative prices.
2. The service validates availability, dish, dietary flags, normalized allergens, quantity, restaurant, deadline and final budget. It uses Decimal for amounts and SQL numeric columns for storage. The ₹40 delivery fee counts towards the payable limit. ETA uses preparation plus a distance estimate from the default address when coordinates exist. A 2 km fallback applies otherwise.
3. A mutation serializes on the user row in PostgreSQL. Cart versions invalidate previous previews. Profile and address changes also invalidate pending consent. A proposed milder alternative keeps the original item until the user chooses a replacement. The service verifies the expected version and replaces the item in one transaction.
4. Preview issues a cryptographically random ID with an expiry and saves the user, version, item snapshot and total. Chat needs a later explicit confirmation and the matching preview ID. Above ₹2,000 an extra approval is required. External clients must collect consent before calling place.
5. Placement rechecks ownership, expiry, item and price snapshots, current constraints and the extra approval. It conditionally consumes the confirmation, creates the order and events, and advances the cart version in the same transaction. The conditional update protects against replay even where row locking differs. A second preview of the old version becomes stale.
6. `simulator.py` advances persisted lifecycle events based on elapsed time. Restart and later reads reconcile due transitions. Cancellation checks ownership and the current lifecycle. No payment processor or courier is connected.

## Operations

Alembic upgrades the schema and the seeder loads the immutable `twiggy_genie_v1/` catalogue. The container runs as an unprivileged user. Start with one API instance for migration and seed ownership. Keep a stable signing secret and PostgreSQL storage between restarts. The browser stores its token in local storage. Protect the origin from untrusted scripts, limit public request rates and configure provider quotas. See [security](docs/SECURITY.md), [release evidence](BUILD_STATUS.md) and [deployment](docs/DEPLOYMENT.md).
