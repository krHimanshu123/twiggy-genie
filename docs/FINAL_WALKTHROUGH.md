# Twiggy Genie walkthrough

## The short explanation

A customer describes a meal, budget and restrictions. Genie proposes an action and asks for clarification when the target is unclear. The same service validates a choice from chat, the restaurant menu or an external MCP client. The customer reviews the actual payable amount and approves that specific cart. Delivery is simulated and persisted.

## Five-minute demo checklist

- [ ] Open a clean browser, sign up, log out and sign back in. Choose Bengaluru, vegetarian, peanut exclusion, a demo address and a ₹1,200 budget. Explain that structured catalogue data cannot guarantee kitchen safety.
- [ ] Open Discover. Ask “Find a vegetarian dosa under 1200”. Compare the restaurant, dish and price with the menu. Open the full menu list to show the original entries. Check a closed restaurant and its disabled controls.
- [ ] Say “Add the first one” and “Make it two”. Verify the quantity and show that delivery is included. For the recorded Gemini example the payable amount was ₹726. A new result can differ.
- [ ] Say “Preview my order”. Show that order history is unchanged. Change the quantity and show why another preview is required. Restore the quantity, preview again and use “Yes, confirm”. Show the order ID and track its events. Use a separate order to demonstrate early cancellation.
- [ ] In a fresh session, try “Swap this for something less spicy” with an empty cart. Show the clarification. With one spicy selection, request alternatives and, if available, say “Swap first”. The proposed options leave the cart untouched until selected.
- [ ] Show MCP Observatory, the eight schemas, the tool trace, the actual provider label and Trust Lab. Run the official client command in [MCP setup](MCP_SETUP.md). Never project tokens, credentials or the contents of private configuration.
- [ ] Explain the two failed dessert tasks and show the [strict model run](../evals/results/eval_20261225T151728339845Z.json) separately from the [offline run](../evals/results/eval_20261225T151733404183Z.json).

## Where to read and modify the code

| File or folder | Responsibility | When changing it |
|---|---|---|
| `frontend/app/app/page.tsx` | Discover, chat, profile, checkout, order view and developer panels | Check focus refresh, expired previews, mobile and keyboard actions |
| `frontend/scripts/dish-sizes.mjs` | Display tiers from prices in restaurant-specific groups | Regenerate derived labels only, then run with `--check` |
| `frontend/next.config.ts` | Same-origin browser proxy | Rebuild after an API origin change |
| `backend/app/main.py`, `auth.py` | Authentication, token provisioning, routes, streams and MCP middleware | Keep identity in the signed Bearer token and check object ownership |
| `backend/app/agent/service.py` | Gemini proposal, conversation context, explicit actions, fallback and trace | Add ambiguity and provider failure tests with each new action |
| `backend/app/mcp/server.py`, `contracts.py` | SDK transport, tool registration and typed responses | Run the external client against real HTTP after schema changes |
| `backend/app/services.py` | Eligibility, ranking, totals, cart changes, preview and placement | Add tests here at the service boundary before relying on the UI |
| `backend/app/models.py`, `models_conversations.py`, `db.py`, `simulator.py` | Durable state, sessions and order transitions | Migrate schema changes and rerun restart and race checks |
| `backend/scripts/seed.py`, `twiggy_genie_v1/` | Seeder and immutable official input | Preserve every identifier and source price |
| `evals/run_evals.py`, `scripts/`, `frontend/scripts/` | Intent checks, SDK client, recovery and browser journeys | Keep failed runs visible and log only sanitized evidence |

## Explain one request end to end

1. Next forwards the authenticated chat request to FastAPI. Recent messages, saved preferences and temporary constraints help interpret phrases such as “it” or “the first one”. The model proposes a typed function. The router can reject that proposal, request a target, or call a read-only tool. A trace records actual calls separately from the proposal.
2. The SDK client passes the Bearer token to the exact `/mcp` route. Initialization negotiates a protocol version. `tools/list` returns names and JSON schemas. `tools/call` supplies typed arguments and receives structured results or an error. The verifier validates real payloads against advertised schemas. A successful REST call alone cannot establish that contract.
3. The server resolves the user and loads dishes by ID. Restaurant descriptions may contain malicious instructions. They carry no authority, are excluded from model decisions and never authorize an action. The service checks current open status, diet, Jain flags, aliases, ETA, quantity and delivery-inclusive budget. A swap must still target the original cart version.
4. A preview records a random ID, owner, version, item snapshot, total and expiry. The later chat reply must explicitly authorize the displayed preview. Above ₹2,000 there is an additional approval. The browser also has a dedicated confirmation action. An external MCP client is responsible for presenting a genuine consent step before submitting the ID. A server cannot infer a human click from a valid client request.
5. Placement rechecks all constraints. User-level serialization, conditional confirmation consumption and a single transaction prevent concurrent reuse. Price or cart changes force another preview. PostgreSQL row locking supports concurrent requests. SQLite is useful for development, with different locking behavior. The tests cover both.
6. Order events survive restarts. The simulator computes due transitions from elapsed time. Tracking can reconcile delayed transitions. The UI polls, and authenticated clients can also subscribe to SSE. Late cancellation and cross-account reads are rejected.

## Failures worth showing

- A stream could return HTTP 200 while the proxy delivered all five updates together at 20.28 seconds. Gzip was buffering the response. Adding `no-transform` in `backend/app/main.py` fixed delivery through Next. The [repeat check](reports/streams-3000.json) received the first event at 0.03 seconds and the rest about five seconds apart. Repeat `scripts/stream_check.py` on the hosted endpoints.
- The SDK rejected an unrecognized host with 421. Exact deployment hosts and a loopback test base restored legitimate access. A wrong host still produces 421 and a foreign origin produces 403 in transport tests.
- A menu output contract advertised an absent description. The real client exposed the inconsistency. The corrected typed contract passed validation for all eight tools.
- A local evaluator request failed when Argon2 could not allocate memory for an unused random password. Evaluator accounts now have an explicit disabled password. A regression test prevents password hashing on that route and verifies password login fails. Registered users retain Argon2.
- A provider 503 caused a labelled fallback on the [initial checkout](reports/conversation-8052-initial.json). A [fresh strict journey](reports/conversation-8052.json) passed six turns. The fallback is still expected when bounded retries fail. Do not attribute the second run to guaranteed provider recovery.
- An earlier evaluation accepted empty discovery results. The harness now counts an unanswered discovery request as a miss. The remaining two misses each leave ₹110 after delivery. There was no qualifying vegetarian dessert with the tree-nut restriction. See [evaluation evidence](EVAL_FAILURES.md).

## Likely questions

**Why use a model if rules still decide?** The model interprets varied requests. Deterministic code can independently reject unsafe effects and return current database prices. The 95% result measures the combined agent on supplied first turns. Separate conversation tests cover context and checkout.

**Can a malicious listing order food?** No catalogue text is parsed as an authorization. Inspect `respond`, `safe_dish`, `preview` and `place`. Even an authenticated caller must provide an unexpired confirmation for the correct account and cart.

**Why can I see fewer than 3,000 cards?** Discovery groups repeated display variants. The full menu control exposes every official entry. The [browser catalogue report](reports/catalogue-browser.json) counts 1,696 grouped entries and 3,000 raw entries. Images illustrate 46 normalized dish families. Display sizes are derived from price tiers and do not prove portion weight.

**What can still fail?** Hosting may buffer events or cold-start slowly. Quota limits can trigger fallback. No public origin or container runtime has passed the final checks yet. Before broader use, configure rate limits, backups, monitoring and retention, address local-storage token exposure, and review real kitchen, payment and fulfilment requirements. See the [release checklist](../BUILD_STATUS.md).
