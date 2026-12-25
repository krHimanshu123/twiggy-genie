# Twiggy Genie

Find Indian food by conversation or menu, check the full price and explicitly approve a simulated order. The immutable contest catalogue contains 120 restaurants and 3,000 dishes across six cities. The app uses Next.js, FastAPI, SQLAlchemy and the official Python MCP SDK.

[Landing](docs/screenshots/storefront/landing-1440.png) · [Discover](docs/screenshots/release/1440-discover.png) · [Checkout](docs/screenshots/release/1440-checkout.png) · [Mobile orders](docs/screenshots/release/390-orders.png) · [Verified results](BUILD_STATUS.md)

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

Open [home](http://127.0.0.1:3000), [Discover](http://127.0.0.1:3000/app), [restaurants](http://127.0.0.1:3000/explore), [API docs](http://127.0.0.1:8001/docs) or [readiness](http://127.0.0.1:8001/ready). The launcher migrates and seeds the configured database, sets the API and MCP ports, then starts and checks both services. Logs and managed process IDs stay under ignored `artifacts/`. Use `-Model` to override the launcher default of `gemini-3.5-flash-lite`. A missing or example signing key gives a fresh development key on each process start. Sign in again after a restart or set a private stable `JWT_SECRET` of at least 32 characters.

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

For the fallback evaluation restart with `-Offline` and omit `--require-gemini`. A missed task returns a nonzero exit code. On 25 December both runs scored 38/40 with no measured constraint violations. Two requests had no eligible dessert in budget. See [failure analysis](docs/EVAL_FAILURES.md). Local PostgreSQL and SDK checks passed. Public hosting and Docker execution are still open.

## Further reading

- [Architecture](ARCHITECTURE.md) and [walkthrough](docs/FINAL_WALKTHROUGH.md) explain the request path, confirmation checks and demo.
- [MCP client setup](docs/MCP_SETUP.md) covers the exact evaluator body and Streamable HTTP endpoint.
- [Deployment and publication](docs/DEPLOYMENT.md) covers production builds, Compose, Neon, Render and Vercel.
- [Illustration provenance](docs/ASSET_ATTRIBUTION.md) and [inventory](docs/reports/catalogue_image_coverage.json) document the 46 dish families. Images illustrate dishes. Use structured catalogue fields for dietary checks. The app cannot verify kitchen practices.
