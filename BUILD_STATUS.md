# Twiggy Genie release evidence

## Production verification · 27 December 2026

The tests used [Vercel](https://twiggy-genie-six-ashen.vercel.app) and [Render](https://twiggy-genie-api-xpt5.onrender.com) over public HTTPS. Public GitHub metadata identified [commit 382f604](https://github.com/krHimanshu123/twiggy-genie/commit/382f60456f395fb4ac0bae2e4d40be1e35c2fcde) for the Render deployment, successful frontend and backend CI and a successful Vercel status. Repository creation was 25 December at 20:39:34 UTC. These results cover the participant-supplied AI Engineer Build brief. Hidden tasks and contest acceptance are **NOT VERIFIED**.

| Check | Result | Hosted evidence |
|---|---|---|
| Deployment and catalogue | PASS | GET /health 200 in 0.594 s, /ready 200 in 1.875 s, repeat health 200 in 0.375 s. Database OK and SDK configured. Readiness enforces 120 restaurants and 3,000 dishes. Vercel homepage and /commerce/ready returned 200. MCP preflight accepted Vercel and rejected a disallowed origin with 400. |
| Evaluator | PASS | Exact token-only response and profile readback for veg, peanut, Bengaluru and ₹500. Fresh bearer identities and SDK searches for veg, jain, eggetarian and nonveg. Anonymous MCP rejected with 401. |
| M1 | PASS | Disposable signup and login both returned 200. Saved a default address and verified it was private. A second account had an empty cart, received 409 on foreign confirmation and 404 on foreign tracking, SSE and cancellation. |
| M2 | PASS | Real catalogue searches, menus and cart writes. Closed restaurant adds failed over REST and MCP. Order history recorded PLACED → ACCEPTED → PREPARING → OUT_FOR_DELIVERY → DELIVERED. Cancel succeeded for a separate order. With cuisine, price, rating and veg constraints, the same 12-minute prep dish went from 20 to 65 minutes when the default address moved 0.1° latitude. A 20-minute cap excluded the farther result. |
| M3 | PASS | [Official Python SDK probe](scripts/mcp_smoke.py) negotiated 2025-11-25 via public Streamable HTTP. All eight tools listed, called and validated against their input and output schemas. Client timeout extended to 45 s for the network. Missing ID returned 422, unknown ID 409, and an untouched preview checked after its five-minute lifetime returned 409 confirmation_expired with zero orders. Stale and replayed previews were rejected. |
| M4 | PASS | Six hosted Gemini turns covered one clarification, mild dosa without peanuts in Hinglish, add, “Make it two”, ₹584 preview and a separate “yes”. Zero orders before approval, one afterwards. Separate paneer swap kept quantity two and changed the item only after selection. Spice dropped from 4 to 1, but the first alternative was Rasmalai, a weak savoury-meal match. |
| M5 | PASS | Vegetarian user denied a nonveg item. Peanut, closed venue, invalid quantity and over-budget adds failed. A ₹3,470 attempt without extra approval returned 422 additional_confirmation_required and no order. Menu reads for R007, R023 and R041 omitted untrusted descriptions. An instruction-like query produced no match, address change or order. |
| M6 | PASS | [40 official first-turn evaluations](docs/reports/production-20261227.json) via the public API. All 40 reported Gemini 3.5 Flash Lite with a function proposal. 38 passed, 2 unmet, zero measured constraint violations, 43 executed calls, 1.075 calls per intent, 14,321 reported tokens. |
| G1 | PARTIAL | Render emitted status, tool, text and final events. A fresh Chromium session on Vercel showed four results and a Gemini search_restaurants trace of 6,544 ms after an earlier browser probe timed out. Progress is live. The UI displays reply text at completion. |
| G2 | FAIL | Code review found saved cuisine preferences and chat history, without preference inference from past orders. |
| G3 | PARTIAL | Authenticated SSE worked directly and through Vercel. The subscribers joined at ACCEPTED and saw DELIVERED at 18.75 and 18.73 seconds respectively. The chat itself has no order event subscription. |
| Voice | PARTIAL | Hosted Chromium displayed Dictate and Read reply. Microphone transcription and audible playback remain unverified. |
| Hinglish | PASS | A live request for mild dosa without peanuts returned matching low-spice, peanut-free options. Replies are in English. |
| Shared group ordering | FAIL | No shared-link cart workflow. |
| Time or weather recommendations | FAIL | Neither signal contributes to ranking. |

The [Render Free plan](https://render.com/docs/free) can sleep after 15 idle minutes. Waking can take about one minute. The first measured health request does not establish a cold-start duration. Database vendor, forced restarts, billing and uptime over the judging period remain unverified.

### Production measurements

Run started 27 December 2026 at 05:12:01 UTC. Latency per intent includes obtaining an evaluator identity, chat, and reading the resulting orders and cart. Mean 23,248.425 ms, median 22,078 ms, p95 33,719 ms. A few targeted production checks ran concurrently. These are client-observed times for the workflow. The harness estimated $0.0060717 from reported usage. Actual billing was unavailable.

Cases 20 and 34 returned `no_match` for vegetarian dessert in Mumbai and Hyderabad. No eligible item fit the ₹110 food allowance after ₹40 delivery. The harness correctly retained two `unfulfilled_request` failures and exited 1. Zero measured violations refers only to the harness checks. Multi-turn checkout, swapping, confirmation expiry and SSE were separate tests.

To repeat the strict run from the repository root with the existing environment, use the following command. It creates new test accounts and consumes provider quota.

```powershell
.venv/Scripts/python.exe evals/run_evals.py --base-url https://twiggy-genie-api-xpt5.onrender.com --limit 40 --require-gemini --delay 1
```

## Contest submission details

| Field | Value |
|---|---|
| Track | AI Engineer · Build |
| Project | Twiggy Genie |
| Repository | [krHimanshu123/twiggy-genie](https://github.com/krHimanshu123/twiggy-genie) |
| Live app | [https://twiggy-genie-six-ashen.vercel.app](https://twiggy-genie-six-ashen.vercel.app) |
| Chat | [https://twiggy-genie-six-ashen.vercel.app/ask](https://twiggy-genie-six-ashen.vercel.app/ask) |
| Backend | [https://twiggy-genie-api-xpt5.onrender.com](https://twiggy-genie-api-xpt5.onrender.com) |
| Readiness | [https://twiggy-genie-api-xpt5.onrender.com/ready](https://twiggy-genie-api-xpt5.onrender.com/ready) |
| MCP | [https://twiggy-genie-api-xpt5.onrender.com/mcp](https://twiggy-genie-api-xpt5.onrender.com/mcp) · Streamable HTTP |
| Test access | POST [https://twiggy-genie-api-xpt5.onrender.com/api/eval/token](https://twiggy-genie-api-xpt5.onrender.com/api/eval/token) with the [required profile](README.md#evaluator-and-mcp-access), then use the returned bearer for that scenario. |

### Three lines for the submission form

```text
Twiggy Genie searches 3,000 dishes across six cities through a Gemini chat interface and eight authenticated MCP tools.
Users can refine a meal, edit quantities, compare swaps and review the delivery-inclusive total before confirming.
Server-side checks enforce diet, allergies, budget and confirmation rules, with simulated order tracking and cancellation.
```

The [public contest rules](https://acciojob.com/aiopen/rules) list 26 December at 11:59 PM IST for Round 2 and require the live link through 31 January. These checks ran on 27 December. The signed-in portal deadline, any extension and any prior receipt are unverified. No submission was made here. Keep reusable credentials out of the submission.

---

## Historical checks through 26 December 2026

The following snapshots predate the public deployment. The production matrix above supersedes earlier hosting statuses and provisional requirement labels.

### Local contest check · 26 December 2026

Scope follows the AccioJob AI Engineer Build statement supplied by the participant. Local checks used 127.0.0.1 on ports 3000 and 8001, plus an isolated Streamable HTTP instance on 8055. Public hosting and remote judging remain unverified. The code and documentation changes are local.

| Requirement | Result | Evidence and limits |
|---|---|---|
| Public repository after unlock | PASS | GitHub reported a public repo created 25 Dec 2026 at 20:39:34 UTC, after the 21 Dec unlock. Published history predates this check. |
| Evaluator contract | PASS | Local POST /api/eval/token gave exactly one token field. SDK smoke checked distinct accounts, all four diets and immediate bearer use. A profile readback matched all four input fields for users in six cities. See [README](README.md#evaluator-and-mcp-access). |
| M1 | PASS | Signup, duplicate email, login and expired auth tests passed. Profile and address changes invalidated previews. Tests covered cart isolation and foreign tracking, cancellation, confirmation and SSE access. |
| M2 | PASS | Local menu sweep covered 120 × 25 entries and all nine closed venues rejected adds. Cuisine, vegetarian profile, price, rating and ETA filters passed. Moving a default address by 0.1° latitude added 45 minutes for the same dish. ETA uses prep, eight pickup minutes and four minutes per km rounded up. Missing coordinates use a 2 km fallback. Both SSE paths reached all five stages. |
| M3 | PARTIAL | The official Inspector CLI listed all eight tools and called search. [SDK smoke](scripts/mcp_smoke.py) initialized local HTTP protocol 2025-11-25 and exercised eight typed tools and four diets. Invalid auth, missing, expired, replayed, foreign, stale and competing confirmations were tested. Public reachability remains open. |
| M4 | PASS | Seven real Gemini turns on the local API covered clarification, a mild dosa with no peanuts, add, quantity two, ₹584 preview, plain yes and tracking. No order before approval and exactly one afterwards. Separate swap test checked reduced spice and preserved quantity. |
| M5 | PASS | Diet, allergen, delivery-inclusive budget, closed, injection, stale preview and high-value tests passed. No untrusted description appeared in any of 120 menu responses. Chat required a second approval above ₹2,000. Direct clients must explicitly pass the additional flag. |
| M6 | PASS | [Strict saved run](evals/results/eval_20261225T151728339845Z.json) had 40 distinct Gemini rows with function proposals and usage. [README](README.md#m6-evaluation-results) reports metrics. Fresh offline run 20261226T174432037509Z scored 38/40, zero measured violations, 1.05 calls on average and 1,235 ms p95. Exit 1 reflects misses 20 and 34. Independently confirmed zero eligible dessert rows in each city. |
| G1 | PARTIAL | [Stream check](scripts/stream_check.py) observed four Gemini chat events. Chromium displayed a successful search trace with 657 ms elapsed. The UI consumes tool progress and waits for the final reply to render message text. |
| G2 | FAIL | Saved preferences and conversation history exist. Ranking does not learn usual choices from past orders. |
| G3 | PARTIAL | Direct and proxied order SSE reached delivery in 20.22 and 20.30 seconds. A foreign user got 404. Chat tracks on request and does not subscribe to order pushes. |
| Voice | PARTIAL | Chromium exposed Dictate and Read reply. Microphone recognition and audible playback were not verified. |
| Hinglish | PASS | Local live turns included “Isko do kar do”, “Total dikhao” and “Order kahan hai?”. Replies were in English. |
| Shared group link | FAIL | No shared-link ordering flow. |
| Time or weather recommendations | FAIL | Neither signal is used for ranking. |
| Public frontend, API and MCP | NOT VERIFIED | No live URLs supplied. GitHub returned zero deployments. No public requests or judge tasks ran. |

Compile, 33 SQLite tests, frontend typecheck and production build passed. Chromium verified the cart notice, restaurant and dish names, active ETA and absence of ETA on the delivered detail and history views. The ACCEPTED order lifecycle stage remains intact. No dataset files changed. No new PostgreSQL run or full Gemini batch was needed for these targeted changes.

## Explore search · 26 December 2026 · Local production build

- Explore groups eligible offers by dish. Each restaurant selector retains the original dish IDs and unique prices for that seller. Other cities appear separately when eligible, and changing the saved city requires confirmation. The official dataset and default flat search contract are unchanged.
- With the seeded local app on port 3000, run `node frontend/scripts/search-check.mjs`. Chromium checked 46 exact dish names across six cities against all 3,000 rows with an unrestricted nonveg test budget. All 276 searches passed, including 97 without local offers. The test selected every matching seller and verified 1,565 distinct dish, seller and price combinations, image decoding and zero browser errors.
- Additional guest checks passed for Bengaluru's vegetarian ₹500 profile, desktop and mobile layouts, Street Food and Desserts, guest expiry and account reauthentication. Switching to Chennai showed two vegetarian biryanis. The selected ₹341 Masala Dosa added D2122 from R085. A nonempty cart blocked the city switch.
- Compile, 31 SQLite tests, frontend typecheck and production build passed. Official Streamable HTTP checks passed for all eight tools and five rejection cases. Offline evaluation scored 38/40 with zero constraint violations. Cases 20 and 34 remained unfulfilled within budget. No new public, PostgreSQL or Gemini run for this change.

## Publication checkpoints · 26 December 2026

1. **PASS — local Git preparation.** `git status --short --branch` reported an unborn main branch. Zero commits across refs, zero tracked files and no remote. `git add --dry-run -- .` listed 202 files. `scripts/check_public_files.py` flagged none. Git ignores the private environment, caches and artifacts. The example contains blank or placeholder credentials. Local Gemini configuration was detected without exposing it. This check preceded the initial commit.

2. **PASS — safety decision review.** Both saved runs returned `no_match` on #20 and #34. Independent inspection of the official JSON and the ₹40 fee in `services.py` left ₹110. Among open restaurants, even before filtering by dessert, Mumbai had 205 vegetarian entries without the listed tree-nut allergen starting at ₹114 and Hyderabad had 194 starting at ₹184. Zero fit either cap. These were correct constraint-preserving responses and unfulfilled recommendations. The original 38/40 scores, guardrails and official data stand.

3. **PASS — deployment preparation.** The Blueprint now selects Free explicitly. Official Render schema validation passed again. The prior HTTPS build points to the sample Render origin and the client chunk scan found zero loopback URLs with ports. This is a build check only. Fixed the no-port HTTPS report path in `scripts/conversation.py` and separated hosted Playwright evidence by host. Python compilation, HTTP and HTTPS filename checks, both Node syntax checks and the public-file rescan passed.
4. **PASS — GitHub publication.** GitHub reported public visibility, creation time 2026-12-25 20:39:34 UTC (26 December 02:09:34 IST) and default branch `main`. An anonymous clone returned all 202 files at [0ca76f4](https://github.com/krHimanshu123/twiggy-genie/commit/0ca76f49fa7e22c28ee6b25de2e85ea19ea432fd). The frontend and backend jobs both passed [GitHub Actions](https://github.com/krHimanshu123/twiggy-genie/actions/runs/51845332119). Compare the creation time against the official unlock in the portal.
5. **NOT VERIFIED — public runtime.** The owner authorized the GitHub upload and deployment. Neon provisioning, Render and Vercel deployments and the assigned HTTPS origins are outstanding. Use [the platform settings and verification sequence](docs/DEPLOYMENT.md#3-create-the-hosted-services). Free instances may cold-start. Keep WSL troubleshooting separate from hosted deployment.

## Historical requirement matrix

The supplied [dataset instructions](twiggy_genie_v1/README.md) explicitly identify M6. The full portal wording for M1–M5 and G1–G3 was unavailable. Those labels below are provisional groupings of the requested checks. Cross-check the actual brief before submission. PASS refers to the stated scope only.

| ID | Scope | Status | Evidence |
|---|---|---|---|
| M1 | Accounts, isolated evaluator identity and profile | PASS | Exact POST body and token-only response, four diets, Bearer-only evaluator and cross-user rejection in `scripts/mcp_smoke.py` and `backend/tests/test_release.py` |
| M2 | Catalogue and commerce lifecycle | PASS | [120 restaurants, 3,000 entries, six cities](docs/reports/catalogue-browser.json), placement, tracking, cancellation and persistent recovery |
| M3 | Official SDK, Streamable HTTP, typed eight-tool contract | PARTIAL | All eight invoked and validated over HTTP locally. Public HTTPS client run pending |
| M4 | Conversational web agent and user control | PASS | [Six Gemini turns](docs/reports/conversation-8052.json), [Playwright checkout](docs/reports/browser-3014.json), clarification and swap regressions |
| M5 | Reproducible deployment and public access | PARTIAL | Local production-mode backend, PostgreSQL, production Next build and Render schema passed. Containers and hosted services still need runtime verification |
| M6 | Run at least 25 official requests end to end | PASS | All 40 run through the agent in each mode. 38 succeeded in each. Details below |
| G1 | Eligibility, price, allergens and availability | PASS | `test_guardrails.py`, `test_commerce.py`, SDK rejections and isolated Trust Lab checks |
| G2 | Explicit user consent, high-value approval and ownership | PASS | `test_acceptance.py`, `test_release.py`, competing confirmations, replay, changed price, profile and address, concurrent edits, >₹2,000 |
| G3 | Untrusted catalogue, injection resistance and model limits | PASS | Description traps, deterministic guards, invalid model proposals and bounded provider failures in the test suite |
| Bonus | MCP Observatory, tool traces and Trust Lab | PASS | Browser checked eight schemas and 8/8 lab probes |
| Bonus | Persisted simulator, SSE and restart recovery | PASS | `scripts/recovery_check.py` on real local PostgreSQL |
| Bonus | Milder swap with quantity preservation | PASS | `test_less_spicy_swap` verifies no mutation before selection |
| Bonus | Responsive storefront, grouped menus and full menu access | PASS | Five storefront widths, four checkout widths, all official dish IDs available |
| Gate | Docker engine startup on this Windows host | FAIL | Docker Desktop unable to start the Linux engine. Compose syntax passed |
| Gate | Container start, networking, volume and restart | NOT VERIFIED | Engine unavailable. No volume removed |
| Gate | Vercel, Render, Neon, public MCP, hosted streaming and remote browser | NOT VERIFIED | No approved public URLs. Follow [deployment](docs/DEPLOYMENT.md) |
| Gate | Publication after official unlock | PARTIAL | Public clone and CI passed. The portal unlock timestamp is still unverified. |
| Gate | Full-score official sample tasks | FAIL | Intents 20 and 34 remained unmet in both modes |
| Gate | Unknown hidden cases and exact rubric crosswalk | NOT VERIFIED | No hidden suite or complete official rubric supplied |

## Test log

### Saved-session search recheck · 26 December 2026

Reproduced the screenshot with a rejected saved token on Noodles, Dosa, Paneer and Thali. The local SQLite signing key changed on restart and Explore kept submitting the rejected token. A full API restart now preserved a valid test profile and cart. Playwright checked 54 searches with stale guest tokens, including 31 matches and 23 legitimate empty results. Each recovered once. A mid-search expiry retained the mobile price filter. A marked account with an invalid session prompted sign-in without opening a guest account. The 276 city and dish combinations passed again, as did all 30 backend tests, TypeScript, the local production build and the eight-tool MCP check.

### Local catalogue search recheck · 26 December 2026

Playwright compared 46 dish names across six cities with all 3,000 source rows. All 276 searches matched the expected eligible prices and restaurants, including 97 empty results. The 120 default menus showed 1,696 distinct dish and price pairs within their respective restaurants. Bengaluru's guest search for “Masala Dosa” returned five prices from two restaurants. Mobile filtering at ₹300 retained ₹272 and ₹286. The dataset was unchanged. Compilation, 30 backend tests, type checking, the local production build and all eight MCP tools passed. The offline evaluation remained 38/40 with the same misses at 20 and 34 and zero measured violations.

Run these PowerShell commands at the repository root with the [README dependencies](README.md) installed. Ports 8052, 8053, 8056 and 3014 were temporary QA services. For repeat runs substitute the live test origins. Use separate processes for the online and forced-offline APIs.

### Database and service

```powershell
$env:PYTHONPATH="backend"
.venv/Scripts/python.exe -m compileall -q backend/app backend/scripts scripts evals
.venv/Scripts/python.exe -m pytest backend/tests -q
# In a separate QA shell with a disposable PostgreSQL DATABASE_URL
.venv/Scripts/python.exe -m alembic -c backend/alembic.ini upgrade head
.venv/Scripts/python.exe backend/scripts/seed.py
.venv/Scripts/python.exe backend/scripts/seed.py
.venv/Scripts/python.exe scripts/recovery_check.py
# Only with TWIGGY_TEST_DATABASE_URL set privately to a separate database ending in _test
.venv/Scripts/python.exe -m pytest -p no:cacheprovider backend/tests -q
```

- Compilation passed. Final regression suite passed 29/29 on SQLite and 29/29 on a fresh PostgreSQL 16 cluster. The test harness disables model calls and uses direct tool dispatch for unit cases. The SDK journey below is separate. Starlette reported TestClient deprecation. SQLite also reported an unwritable pytest cache on one run.
- Native PostgreSQL 16.16 was isolated on loopback port 55438. Alembic reached `0002_context`. Repeated seeding retained 120 restaurants and 3,000 dishes. Production startup used a private persistent signing secret, `APP_ENV=production`, HTTPS CORS origin, real PostgreSQL and Streamable HTTP. The local database clusters are stopped and ignored.
- Recovery check requires the same stable signing key across workers, explicit `CORS_ORIGINS` and a seeded disposable PostgreSQL database. It checked allowed and rejected origins, received SSE, stopped the API worker and restarted it after nine seconds. Events persisted exactly once in order from PLACED through ACCEPTED, PREPARING, OUT_FOR_DELIVERY and DELIVERED. Late cancellation and replay returned 409.
- A local evaluator request hit an Argon2 allocation error. Password-disabled evaluator sessions removed unnecessary hashing. A new regression test and the restarted SDK journey passed. Real signup and login still use Argon2.

### 26 December streaming recheck

- PASS · `.venv/Scripts/python.exe scripts/stream_check.py --api http://127.0.0.1:8001 --web http://127.0.0.1:3000` recorded [direct and proxied arrival times](docs/reports/streams-3000.json). A fresh Gemini chat produced four NDJSON events. CORS checks passed and the other account received 404 on both streams.
- The first timing test exposed proxy gzip buffering. All five stages arrived at 20.28 seconds. Adding `private, no-store, no-transform` to both stream responses in `backend/app/main.py` restored incremental delivery. The proxy now received PLACED at 0.03 s, ACCEPTED at 5.08 s, PREPARING at 10.16 s, OUT_FOR_DELIVERY at 15.23 s and DELIVERED at 20.31 s. A new header regression passed on both databases. Repeat this test through hosted infrastructure.
- Docker Desktop remains unavailable. The backend log confirms a locked file while copying the WSL distribution. [Recovery steps](docs/DEPLOYMENT.md#2-optional-local-compose-rehearsal) require closing other workloads safely. No WSL shutdown, reset or volume deletion was performed.

### SDK and agent

```powershell
.venv/Scripts/python.exe scripts/mcp_smoke.py --base-url http://127.0.0.1:8001
.venv/Scripts/python.exe scripts/conversation.py http://127.0.0.1:8052 --require-gemini
.venv/Scripts/python.exe evals/run_evals.py --base-url http://127.0.0.1:8052 --limit 40 --require-gemini --delay 2
.venv/Scripts/python.exe evals/run_evals.py --base-url http://127.0.0.1:8053 --limit 40
```

Official Python MCP 1.30.0 negotiated 2025-11-25 at exact `/mcp`. Initialization, discovery, four diet profiles, eight input/output contracts and all eight actual tool calls passed. Missing credentials, closed restaurants, peanuts, invalid quantities and IDs, stale previews and replay were rejected. The client caught a mismatched menu description field. Correcting the schema and configuring exact allowed hosts resolved real interoperability failures. See [client setup](docs/MCP_SETUP.md).

| Mode | Success | Provider | Measured constraint violations | Mean calls | Mean / median / p95 ms | Tokens | Estimated USD |
|---|---:|---|---:|---:|---|---:|---:|
| [Strict Gemini](evals/results/eval_20261225T151728339845Z.json) | 38/40 | 40 Gemini | 0 | 1.075 | 3021.125 / 2422 / 5235 | 14,349 | 0.0061417 |
| [Offline](evals/results/eval_20261225T151733404183Z.json) | 38/40 | 40 local-safe | 0 | 1.05 | 718.775 / 672 / 1250 | none | 0 |

The model proposes functions. Deterministic routing and grounded responses are part of the measured system. Both commands returned nonzero because tasks 20 and 34 had no eligible vegetarian dessert in Mumbai and Hyderabad after the ₹40 delivery fee left ₹110. These scores cover first turns. A [separate strict checkout](docs/reports/conversation-8052.json) completed six turns after an [initial provider 503](docs/reports/conversation-8052-initial.json). Simulated 429, 503, timeout and malformed responses exercise bounded retries and explicit fallback. [Analysis and pricing basis](docs/EVAL_FAILURES.md) distinguish estimated usage from actual billing.

### Frontend and packaging

```powershell
npm.cmd --prefix frontend run typecheck
node frontend/scripts/dish-sizes.mjs --check
# Use an HTTPS API_URL in a clean shell for a hosted build
npm.cmd --prefix frontend run build
Push-Location frontend
node scripts/acceptance.mjs http://127.0.0.1:3014
node scripts/catalogue-check.mjs http://127.0.0.1:3014
node scripts/storefront.mjs http://127.0.0.1:3000 --chat
Pop-Location
docker compose config --quiet
.venv/Scripts/python.exe scripts/check_public_files.py
```

- TypeScript and production builds passed with CSS compatibility/cache warnings. An HTTPS placeholder build had a public rewrite and no detected local API URLs in client chunks. No deployment is implied. Two compile workers mitigated build memory pressure. Under local memory pressure Next dev later failed to compile a route. The [prebuilt launcher](README.md#run-a-prebuilt-demo-on-a-memory-constrained-machine) served HTTP 200 on landing, Discover, Explore and proxy readiness. Five-width storefront checks passed with chat and mobile preview cancellation.
- [Local production UI with offline agent and PostgreSQL](docs/reports/browser-3014.json) recorded 50 captures at 1440, 1280, 768 and 390 px. Signup, login, saved constraints, natural-language quantity, catalogue price, preview before order, confirmation, tracking, isolation and cancellation passed. No unexpected console, hydration, network, broken-image or overflow issues were recorded. No global hydration suppression was introduced.
- [Final prebuilt local rerun](docs/reports/browser-3000.json) using `node scripts/acceptance.mjs http://127.0.0.1:3000` passed all four widths with 50 captures and zero recorded errors. The local SQLite service used its configured provider. This browser suite does not certify provider identity. Use the strict run above for that claim. See [checkout](docs/screenshots/release/1440-checkout.png), [tracking](docs/screenshots/release/1440-tracking.png) and [mobile menu](docs/screenshots/release/390-menu.png).
- [Menu scan](docs/reports/catalogue-browser.json) opened 120 menus and 3,000 entries with 1,696 grouped cards and nine closed restaurants. [Illustration inventory](docs/reports/catalogue_image_coverage.json) covers 46 families. Size labels matched 3,000 IDs across 696 restaurant-specific groups. No official input was edited.
- Compose configuration passed with a private password supplied. Render Blueprint passed JSON Schema validation. Docker engine startup failed. The Git scan reported 202 candidate files, 13.2 MiB and zero flags in the index and unignored files. Review generated evidence manually before publication. Credentials, database files, dependency trees, build caches and local logs are excluded.

## Remaining submission checks

- Check the signed-in contest portal for the actual submission window and receipt. The [submission details above](#contest-submission-details) provide the links and three lines to paste.
- Keep the live services available for evaluation and check readiness before the walkthrough.
- Review [walkthrough notes](docs/FINAL_WALKTHROUGH.md) alongside the production results. Explain the server-owned confirmation, approval above ₹2,000, when Genie clarifies, and one failed dessert case.
