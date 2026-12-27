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

## Production paths verified on 27 December 2026

The [Vercel UI](https://twiggy-genie-six-ashen.vercel.app) sends same-origin requests through `/commerce/*` to the [Render API](https://twiggy-genie-api-xpt5.onrender.com). Both [direct readiness](https://twiggy-genie-api-xpt5.onrender.com/ready) and [proxied readiness](https://twiggy-genie-six-ashen.vercel.app/commerce/ready) reported ready. The database check requires exactly 120 restaurants and 3,000 dishes and the MCP app. Production configuration requires PostgreSQL. The public probe cannot identify its hosting vendor.

External clients obtain a fresh token from [the evaluator route](https://twiggy-genie-api-xpt5.onrender.com/api/eval/token) with POST and connect directly to [Streamable HTTP MCP](https://twiggy-genie-api-xpt5.onrender.com/mcp). The official Python client initialized, listed and called all eight tools. A browser preflight accepted the Vercel origin and rejected an unrelated origin. Authentication still requires the user's bearer token.

Gemini proposes a function. The agent verifies the turn, applies deterministic routing and calls the commerce tools. During a hosted checkout, Gemini proposed preview on the final turn. The agent invoked placement only after a separate “yes” and matching preview. A proposal alone cannot authorize an order.

The chat endpoint sends NDJSON status, tool, text and final reply events. The browser shows tool progress, then renders the final message. A separate authenticated SSE stream delivered status changes through Render and Vercel. The tracking screen polls. Chat does not subscribe to that SSE feed. Saved preferences and conversation context do not infer favourites from order history.

## Boundaries

- `frontend/next.config.ts` proxies same-origin requests to the server-only API origin. The App Router UI lives in `frontend/app/`. Chat reads NDJSON events from `/api/chat/stream`. Tracking refreshes the authenticated order periodically. A separate SSE endpoint exposes `/api/orders/{id}/events`.
- `backend/app/main.py` provides request IDs, CORS, root links, liveness, database/catalogue readiness, authentication and the SDK route. Readiness requires 120 restaurants, 3,000 dishes and an MCP application. It does not call Gemini.
- `auth.py` verifies expiring HMAC-signed Bearer tokens. This is a compact custom format. Registered passwords use Argon2. Evaluator accounts have password login disabled. A request-scoped token supplies MCP identity. Tools open their own sessions and resolve the user again. Supplying an ID in a payload cannot select another account.
- `agent/service.py` combines native Gemini function proposals with saved preferences, temporary conversation state and explicit action rules. It calls the official SDK over HTTP. Tests can select direct transport. Production requires Streamable HTTP. The model receives bounded context and tool definitions. Restaurant descriptions are untrusted and excluded from the decision path.
- `mcp/server.py` registers eight functions with FastMCP. `mcp/contracts.py` defines typed structured results. MCP and REST share `services.py`. Host and Origin checks use configured domains plus loopback for internal calls.

## Data Model

The [commerce models](backend/app/models.py) and [conversation models](backend/app/models_conversations.py) share SQLAlchemy metadata. [0001_initial](backend/migrations/versions/0001_initial.py) creates the registered tables from that metadata. [0002_context](backend/migrations/versions/0002_context.py) creates `ordering_context` if missing on an existing installation. The first revision therefore depends on the models loaded when it runs.

The diagram shows all 15 tables, their keys and selected fields. Lines follow declared foreign keys. Cardinalities describe what the schema permits, including an empty cart and an optional user on an audit event.

```mermaid
erDiagram
    users ||--o| user_profiles : has
    users ||--o{ user_addresses : saves
    users ||--o| carts : owns
    users ||--o{ confirmations : receives
    users ||--o{ orders : places
    users ||--o{ conversation_sessions : starts
    users ||--o| ordering_context : maintains
    users |o--o{ audit_events : associated_with
    restaurants ||--o{ dishes : offers
    restaurants ||--o{ orders : fulfils
    carts ||--o{ cart_items : contains
    dishes ||--o{ cart_items : identifies
    orders ||--o{ order_items : contains
    orders ||--o{ order_events : records
    conversation_sessions ||--o{ conversation_messages : contains

    users {
        int id PK
        string email UK
    }
    user_profiles {
        int user_id PK, FK
        string diet
        int budget
    }
    user_addresses {
        int id PK
        int user_id FK
        boolean is_default
    }
    restaurants {
        string id PK
        boolean is_open
    }
    dishes {
        string id PK
        string restaurant_id FK
        decimal price
    }
    carts {
        int id PK
        int user_id FK, UK
        int version
    }
    cart_items {
        int id PK
        int cart_id FK
        string dish_id FK
        int quantity
    }
    confirmations {
        string id PK
        int user_id FK
        int cart_version
        decimal total
        text snapshot
        datetime expires_at
        datetime used_at
        boolean high_value_confirmed
    }
    orders {
        string id PK
        int user_id FK
        string restaurant_id FK
        string status
        decimal total
    }
    order_items {
        int id PK
        string order_id FK
        string dish_id
        string dish_name
        decimal unit_price
        int quantity
    }
    order_events {
        int id PK
        string order_id FK
        string status
        datetime created_at
    }
    conversation_sessions {
        int id PK
        int user_id FK
    }
    conversation_messages {
        int id PK
        int session_id FK
    }
    ordering_context {
        int user_id PK, FK
        text state
    }
    audit_events {
        int id PK
        int user_id FK
        string action
    }
```

### Ownership and history

- **Identity and preferences.** The bearer token identifies the owner. Profile and ordering context each use the user ID as their primary key. Saved diet, city, allergens, budget and cuisine preferences live in the profile. Temporary request state lives in the context. Addresses belong to individual users. Messages inherit ownership through the session. The schema allows audit events without a user.
- **Catalogue and cart.** Restaurants and dishes are shared catalogue records. A unique `carts.user_id` allows at most one cart per user. The composite constraint `uq_cart_dish` permits one row per cart and dish. Quantity changes update the line. The service enforces one restaurant per cart.
- **Consent.** A confirmation ID identifies a particular preview. Its user ID, cart version, serialized snapshot and total bind it to the reviewed basket. There is no cart or order foreign key on a confirmation. A successful checkout marks the preview used, records the order, clears the cart and increments its version in one transaction.
- **Orders and events.** Tracking, cancellation and event access check the order owner. Each order references its restaurant. Its lines copy the dish ID, name, quantity and unit price so the order survives menu edits. The copied dish ID has no foreign key to `dishes`. Placement records `PLACED`. The simulator persists later status changes with timestamps, and cancellation records `CANCELLED`. The current status is stored on the order and the timeline reads its events in timestamp order.

## From selection to durable order

1. Search applies the user's saved and active constraints. The UI groups equivalent image and price entries for browsing and exposes the full catalogue per menu. Display labels do not replace official IDs or alter authoritative prices.
2. The service validates availability, dish, dietary flags, normalized allergens, quantity, restaurant, deadline and final budget. It uses Decimal for amounts and SQL numeric columns for storage. The ₹40 delivery fee counts towards the payable limit. ETA uses preparation plus a distance estimate from the default address when coordinates exist. A 2 km fallback applies otherwise.
3. A mutation serializes on the user row in PostgreSQL. Cart versions invalidate previous previews. Profile and address changes also invalidate pending consent. A proposed milder alternative keeps the original item until the user chooses a replacement. The service verifies the expected version and replaces the item in one transaction.
4. Preview issues a cryptographically random ID with an expiry and saves the user, version, item snapshot and total. Chat needs a later explicit confirmation and the matching preview ID. Above ₹2,000 an extra approval is required. External clients must collect consent before calling place.
5. Placement rechecks ownership, expiry, item and price snapshots, current constraints and the extra approval. It conditionally consumes the confirmation, creates the order and events, and advances the cart version in the same transaction. The conditional update protects against replay even where row locking differs. A second preview of the old version becomes stale.
6. `simulator.py` advances persisted lifecycle events based on elapsed time. Restart and later reads reconcile due transitions. Cancellation checks ownership and the current lifecycle. No payment processor or courier is connected.

## Engineering Trade-offs

| Decision | Benefit and cost |
|---|---|
| Next.js and FastAPI | A same-origin Next.js rewrite keeps the UI on one browser origin while FastAPI serves both web and external clients. The proxy adds a network hop, so readiness and streaming need checks on both paths. |
| PostgreSQL and SQLite | Production requires PostgreSQL. SQLite keeps local setup small but ignores row locks requested by `SELECT FOR UPDATE`. The service serializes mutations with a user-row update and conditionally consumes the preview. SQLite tests alone cannot establish PostgreSQL concurrency behaviour. |
| Official MCP SDK over Streamable HTTP | Genie and external clients use the same typed tools and commerce rules. Opening an HTTP client and initializing an MCP session for each tool adds latency. Direct calls in isolated tests skip that transport cost and cannot prove remote interoperability. |
| Deterministic validation | Gemini can interpret natural language. Server code rechecks catalogue facts, diet, allergens, availability, budget and authority before acting. Explicit rules can miss phrasing or return a poor culinary substitute even when it meets the constraints. |
| Expiring confirmation IDs | A random single-use ID, ownership check and five-minute default expiry limit replay. A changed cart or expired preview requires another review. Above ₹2,000, the service requires additional approval. An external assistant must collect genuine consent before asserting it. |
| Simulated delivery | Preparation time and distance give an ETA without live GPS. Persisted events support a repeatable tracking demo. The simulation clock is separate from the ETA. No courier is dispatched and no payment is collected. |
| Gemini and fallback | The [production run](docs/reports/production-20261227.json) averaged 23.25 seconds per full evaluation and estimated $0.0060717 for the batch. Timing includes API reads and account setup. Actual billing was unavailable. When Gemini is disabled or planning fails, local rules handle supported requests with less language flexibility. Strict evaluations flag fallback turns. |
| Render Free | Hosting can sleep after 15 idle minutes. A wake-up can outlast the browser timeout. The readiness check below helps distinguish service startup from a failed checkout. |
| Optional features | Polling keeps the tracking screen simple but leaves chat without pushed updates. Saved preferences require explicit input. The app does not learn from past orders, coordinate group links or rank by time or weather. Voice relies on browser speech support. |

## Operations

The repository [Render Blueprint](render.yaml) selects the Free plan. [Render documents](https://render.com/docs/free) that free web services spin down after 15 minutes without inbound traffic and can take about a minute to wake. The browser's 35-second API and 38-second chat timeouts can expire first. Before a demo, check the read-only readiness URL until it reports ready. After an interrupted write, inspect cart and order state before retrying. The production checks did not force a cold start or restart. See [release evidence](BUILD_STATUS.md) for timings.

Alembic upgrades the schema and the seeder loads the immutable `twiggy_genie_v1/` catalogue. The container runs as an unprivileged user. Start with one API instance for migration and seed ownership. Keep a stable signing secret and PostgreSQL storage between restarts. The browser stores its token in local storage. Protect the origin from untrusted scripts, limit public request rates and configure provider quotas. See [security](docs/SECURITY.md), [release evidence](BUILD_STATUS.md) and [deployment](docs/DEPLOYMENT.md).
