# Twiggy Genie

Find Indian food by conversation or menu, check the full price and explicitly approve a simulated order. The immutable contest catalogue contains 120 restaurants and 3,000 dishes across six cities. The app uses Next.js, FastAPI, SQLAlchemy and the official Python MCP SDK.

[Landing](docs/screenshots/storefront/landing-1440.png) · [Discover](docs/screenshots/release/1440-discover.png) · [Checkout](docs/screenshots/release/1440-checkout.png) · [Mobile orders](docs/screenshots/release/390-orders.png) · [Verified results](BUILD_STATUS.md)

## Live demo

[Open Twiggy Genie](https://twiggy-genie-six-ashen.vercel.app) · [Ask Genie](https://twiggy-genie-six-ashen.vercel.app/ask) · [Public repository](https://github.com/krHimanshu123/twiggy-genie) · [Production checks](BUILD_STATUS.md#production-verification--27-december-2026)

| Service | Public endpoint |
|---|---|
| FastAPI on Render | [https://twiggy-genie-api-xpt5.onrender.com](https://twiggy-genie-api-xpt5.onrender.com) |
| Health and readiness | [Process](https://twiggy-genie-api-xpt5.onrender.com/health) · [Database and catalogue](https://twiggy-genie-api-xpt5.onrender.com/ready) · [Vercel proxy](https://twiggy-genie-six-ashen.vercel.app/commerce/ready) |
| Evaluator | POST [https://twiggy-genie-api-xpt5.onrender.com/api/eval/token](https://twiggy-genie-api-xpt5.onrender.com/api/eval/token) |
| Streamable HTTP | [https://twiggy-genie-api-xpt5.onrender.com/mcp](https://twiggy-genie-api-xpt5.onrender.com/mcp) with a per-user bearer |

The [Render Free plan](https://render.com/docs/free) can spin down after 15 idle minutes. Waking can take about a minute. Open readiness first and wait for `ready` before a demo. If a write times out, check the cart and orders before retrying.

Chat shows tool progress and a final reply with a trace. Use Orders for live tracking. Chat has no automatic order pushes or learned favourites from previous orders. Hinglish requests work for the tested phrases. Voice depends on browser support. Shared group links and time or weather suggestions are unavailable.

## Run on Windows

Use Python 3.12, Node 22 and PowerShell from the repository root. Preserve any existing private `.env`. A fresh copy defaults to SQLite. For local Gemini calls configure the backend secret privately. Use `-Offline` on the launcher for deterministic replies without model calls.

```powershell
python -m venv .venv
.venv/Scripts/python.exe -m pip install -r backend/requirements.txt
.venv/Scripts/python.exe -m pip install Pillow
npm.cmd ci --prefix frontend
if (!(Test-Path .env)) { Copy-Item .env.example .env }
powershell.exe -NoProfile -ExecutionPolicy Bypass -File scripts/dev.ps1
```

Open [home](http://127.0.0.1:3000), [Discover](http://127.0.0.1:3000/app), [restaurants](http://127.0.0.1:3000/explore), [API docs](http://127.0.0.1:8001/docs) or [readiness](http://127.0.0.1:8001/ready). The launcher migrates and seeds the configured database, sets the API and MCP ports, then starts and checks both services. Logs and managed process IDs stay under ignored `artifacts/`. Use `-Model` to override the launcher default of `gemini-3.5-flash-lite`. Local SQLite development uses a private key in ignored `artifacts/local-session.key` when a strong `JWT_SECRET` is absent. Keep that file private and in place to preserve unexpired sessions across restarts. Production requires its own stable `JWT_SECRET` of at least 32 characters.

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File scripts/stop.ps1
```

If Windows rejects port 8001 with error 10013, pick a free port with `-ApiPort 8021` on both scripts and update the test base URL. An optional `-WebPort 3012` also requires the corresponding local origin in `CORS_ORIGINS`. Stop manually started servers in their own terminals.

## Run a prebuilt demo on a memory-constrained machine

Stop the managed dev servers first. Use a fresh PowerShell window at the repository root. Build once after each UI or API origin change. Run only the last command on subsequent starts. The launcher checks the built rewrite against the selected port. Use the standard stop command above.

```powershell
$env:TWIGGY_LOCAL_BUILD="1"
$env:TWIGGY_DIST=".next-local"
$env:API_URL="http://127.0.0.1:8001"
$env:RAYON_NUM_THREADS="2"
$env:NODE_OPTIONS="--max-old-space-size=512"
npm.cmd --prefix frontend run build
powershell.exe -NoProfile -ExecutionPolicy Bypass -File scripts/dev.ps1 -Built local
```

Keep these local overrides out of hosting. For the HTTPS build use a clean shell and follow [deployment](docs/DEPLOYMENT.md).

## Try a checkout

Set a vegetarian profile in Bengaluru and a ₹1,200 budget. Ask “Find a vegetarian dosa under 1200”, “Add the first one”, “Make it two” and “Preview my order”. Review delivery and total before saying “Yes, confirm”. Track the order. Check MCP Observatory and run the isolated Trust Lab probes. A new browser can also use a temporary evaluator session.

## Evaluator and MCP access

Use the backend origin for both endpoints. This production example creates a fresh test user. Keep the returned token private.

```powershell
$api = "https://twiggy-genie-api-xpt5.onrender.com"
$body = '{"diet":"veg","allergens":["peanut"],"city":"Bengaluru","budget":500}'
$session = Invoke-RestMethod -Method Post -Uri "$api/api/eval/token" -ContentType "application/json" -Body $body
$headers = @{ Authorization = "Bearer " + $session.token }
```

`POST /api/eval/token` returns only `{"token":"..."}`. The four diets are `veg`, `jain`, `eggetarian` and `nonveg`. Connect a Streamable HTTP client to `$api/mcp` with the Authorization header above. See [client setup](docs/MCP_SETUP.md). Keep the same bearer for every call in a scenario.

The eight tools are `search_restaurants`, `get_menu`, `add_to_cart`, `view_cart`, `preview_order`, `place_order`, `track_order` and `cancel_order`. Review the current preview with the user before sending its single-use confirmation ID. The default lifetime is five minutes. A cart change requires another preview. Above ₹2,000, obtain additional explicit approval before setting `high_value_confirmed`.

## Verify

Keep the services running. The scripts create test users and simulated orders. Install Chromium once. Gemini runs consume provider quota.

```powershell
$env:PYTHONPATH="backend"
$api="http://127.0.0.1:8001"
.venv/Scripts/python.exe -m compileall -q backend/app backend/scripts scripts evals
.venv/Scripts/python.exe -m pytest backend/tests -q
.venv/Scripts/python.exe scripts/sync_food_images.py
.venv/Scripts/python.exe scripts/mcp_smoke.py --base-url $api
.venv/Scripts/python.exe scripts/stream_check.py --api $api --web http://127.0.0.1:3000
.venv/Scripts/python.exe scripts/conversation.py $api --require-gemini
.venv/Scripts/python.exe evals/run_evals.py --base-url $api --limit 40 --require-gemini --delay 2
Push-Location frontend
npm.cmd run typecheck
node scripts/dish-sizes.mjs --check
npx.cmd playwright install chromium
node scripts/acceptance.mjs http://127.0.0.1:3000
node scripts/catalogue-check.mjs http://127.0.0.1:3000
Pop-Location
```

For the fallback evaluation restart with `-Offline` and omit `--require-gemini`. A missed task returns a nonzero exit code.

## M6 evaluation results

### Public Render run · 27 December 2026

[Redacted results for all 40 official intents](docs/reports/production-20261227.json) · [Production verification and submission details](BUILD_STATUS.md)

| Strict production run | Result |
|---|---|
| Model | Gemini 3.5 Flash Lite, 40 function proposals, zero fallback rows |
| Task success | 38/40 (95%) |
| Measured constraint violations | 0 |
| Tool calls | 43 total, 1.075 per intent |
| Mean / median / p95 latency | 23,248.425 / 22,078 / 33,719 ms |
| Usage and cost | 14,321 reported tokens, $0.0060717 estimated by the harness. Actual billing unavailable. |

Timing covers account creation, the chat turn and readback of order and cart state. Each task starts with a fresh user. The harness returned exit code 1 for two unmet dessert requests, cases 20 and 34. Neither city had a qualifying vegetarian dessert within the delivery-inclusive cap. Separate hosted tests covered the quantity edit, swap, preview, explicit yes and simulated delivery.

### Earlier local runs

Each sample runs as a fresh user through HTTP chat. The harness checks responses against the catalogue, user constraints and cart/order state. These are first-turn tasks. The [separate checkout](docs/reports/conversation-8052.json) exercises edits, preview, confirmation and tracking.

| Saved run, 25 Dec 2026 | Success | Measured constraint violations | Mean calls | Latency ms, mean / median / p95 | Model cost |
|---|---:|---:|---:|---|---|
| [Strict Gemini 3.5 Flash Lite](evals/results/eval_20261225T151728339845Z.json) | 38/40 | 0 | 1.075 | 3021.125 / 2422 / 5235 | $0.0061417 estimated |
| [Local fallback](evals/results/eval_20261225T151733404183Z.json) | 38/40 | 0 | 1.05 | 718.775 / 672 / 1250 | $0 model calls |

All 40 strict rows recorded Gemini function proposals and usage, with 14,349 tokens and 43 executed tool calls. The script estimates cost using token counts and configured rates. Actual billing was unavailable. The deterministic rules validate tool actions. Cases 20 and 34 missed the dessert request in Mumbai and Hyderabad. After ₹40 delivery, the ₹150 cap left ₹110 for food. Both count as failures. See [failure analysis](docs/EVAL_FAILURES.md) and [current local verification and deployment gaps](BUILD_STATUS.md).

## AI Usage Log

OpenAI Codex assisted with development and wrote code, tests and documentation in this repository. Gemini serves a separate role at runtime by proposing tool calls for Genie.

| Area | Codex contribution |
|---|---|
| Implementation and debugging | Edited the FastAPI catalogue search and session handling, fixed duplicate results and added support for a plain “yes” tied to a pending preview. Checked stale, expired and reused confirmations. |
| Web UI | Built the grouped dish cards and restaurant and size selectors. Updated cart feedback, order names and delivered-order ETA display. Used Playwright to inspect desktop and mobile results. |
| Testing | Added regression tests, checked dish and city combinations against the original catalogue, exercised the official MCP client and ran the production Gemini evaluation. Reconciled the [redacted results](docs/reports/production-20261227.json) with the run output. |
| Deployment and documentation | Helped prepare Render configuration and setup instructions. Verified the public Render API, MCP endpoint and Vercel proxy, checked CI, and wrote the release evidence, architecture notes and evaluator instructions. |

The project owner supplied the AccioJob brief, reported search and session problems with screenshots, reviewed the revised search experience, provided the deployed backend URL and approved publication. The [verification log](BUILD_STATUS.md) distinguishes automated checks from observations. It does not establish independent human review of every line or manual execution of every test.

**Known limits.** Two of the 40 production tasks returned no eligible dessert. A tested milder swap suggested Rasmalai for paneer. Chat shows tool progress but renders the completed reply and has no automatic tracking updates. Past-order learning, group links and time or weather recommendations are absent. Voice controls appeared in the browser, but microphone input and audible playback remain unverified.

## Further reading

- [Architecture](ARCHITECTURE.md) and [walkthrough](docs/FINAL_WALKTHROUGH.md) explain the request path, confirmation checks and demo.
- [MCP client setup](docs/MCP_SETUP.md) covers the exact evaluator body and Streamable HTTP endpoint.
- [Deployment and publication](docs/DEPLOYMENT.md) covers production builds, Compose, Neon, Render and Vercel.
- [Illustration provenance](docs/ASSET_ATTRIBUTION.md) and [inventory](docs/reports/catalogue_image_coverage.json) document the 46 dish families. Images illustrate dishes. Use structured catalogue fields for dietary checks. The app cannot verify kitchen practices.
