# Twiggy Genie release evidence

26 December 2026 · **PARTIAL** · Local integration is verified. Public submission remains open. [krHimanshu123/twiggy-genie](https://github.com/krHimanshu123/twiggy-genie) is public. The application checks below used loopback origins. Hosted services have yet to be verified. Previous journal and audit entries describe older snapshots.

## Publication checkpoints · 26 December 2026

1. **PASS — local Git preparation.** `git status --short --branch` reported an unborn main branch. Zero commits across refs, zero tracked files and no remote. `git add --dry-run -- .` listed 202 files. `scripts/check_public_files.py` flagged none. Git ignores the private environment, caches and artifacts. The example contains blank or placeholder credentials. Local Gemini configuration was detected without exposing it. This check preceded the initial commit.

2. **PASS — safety decision review.** Both saved runs returned `no_match` on #20 and #34. Independent inspection of the official JSON and the ₹40 fee in `services.py` left ₹110. Among open restaurants, even before filtering by dessert, Mumbai had 205 vegetarian entries without the listed tree-nut allergen starting at ₹114 and Hyderabad had 194 starting at ₹184. Zero fit either cap. These were correct constraint-preserving responses and unfulfilled recommendations. The original 38/40 scores, guardrails and official data stand.

3. **PASS — deployment preparation.** The Blueprint now selects Free explicitly. Official Render schema validation passed again. The prior HTTPS build points to the sample Render origin and the client chunk scan found zero loopback URLs with ports. This is a build check only. Fixed the no-port HTTPS report path in `scripts/conversation.py` and separated hosted Playwright evidence by host. Python compilation, HTTP and HTTPS filename checks, both Node syntax checks and the public-file rescan passed.
4. **PASS — GitHub publication.** GitHub reported public visibility, creation time 2026-12-25 20:39:34 UTC (26 December 02:09:34 IST) and default branch `main`. An anonymous clone returned all 202 files at [0ca76f4](https://github.com/krHimanshu123/twiggy-genie/commit/0ca76f49fa7e22c28ee6b25de2e85ea19ea432fd). The frontend and backend jobs both passed [GitHub Actions](https://github.com/krHimanshu123/twiggy-genie/actions/runs/51845332119). Compare the creation time against the official unlock in the portal.
5. **NOT VERIFIED — public runtime.** The owner authorized the GitHub upload and deployment. Neon provisioning, Render and Vercel deployments and the assigned HTTPS origins are outstanding. Use [the platform settings and verification sequence](docs/DEPLOYMENT.md#3-create-the-hosted-services). Free instances may cold-start. Keep WSL troubleshooting separate from hosted deployment.

## Requirement matrix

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

## Submission checklist

Deadline supplied by the owner is **27 December 2026, 11:59 PM IST**. Verify portal fields and the actual unlock timestamp before acting.

- [ ] Match the portal's exact M/G text, repository creation rule, submission fields and permitted evidence against this report.
- [ ] Confirm historical credential rotation and private settings. Compare the public repository creation time against the official unlock and verify CI at the exact submitted commit.
- [ ] Complete the [deployment runbook](docs/DEPLOYMENT.md). Confirm the public frontend, API, token route and exact MCP URL from an unauthenticated network. Keep the service available for the evaluation period.
- [ ] Repeat SDK, Gemini, browser, SSE, CORS, restart and isolation checks on the actual hosts. Save sanitized, timestamped reports and update the gate statuses.
- [ ] Submit the required repository and hosted links, evaluator instructions and requested demo/evaluation evidence through the portal. Never submit a reusable token or secret. Verify the receipt before the deadline.
- [ ] Rehearse the [walkthrough](docs/FINAL_WALKTHROUGH.md), including a refusal, a changed preview, an actual model trace, an offline trace and the two missed intents.
