# Release runbook

[GitHub publication](https://github.com/krHimanshu123/twiggy-genie) is complete. For this repository skip sections 1 and 2 and [start with Neon](#a-neon-postgresql). The [Render Blueprint launch link](https://render.com/deploy?repo=https%3A%2F%2Fgithub.com%2FkrHimanshu123%2Ftwiggy-genie) selects the published repository. Review the plan and settings before applying. [Import the same repository in Vercel](https://vercel.com/new) after Render assigns the API domain.

No public application URL has been verified. Substitute the actual assigned hosts in the commands. Keep secrets in the respective platform's private configuration. Do not copy the development environment to the cloud.

## 1. Check the source before authorizing publication

1. Confirm the official brief has unlocked. Confirm permission to redistribute the supplied dataset and include all required files. Review the historical credential note in `docs/ENGINEERING_AUDIT.md`. If a previously exposed key remains active, rotate it in the provider console and update private configuration. Never paste credentials into Git, reports or chat.
2. From PowerShell, prepare a local commit. The following initial publication instructions apply only to a fresh repository with an unborn `main` branch and no remote. Check the author identity privately and use your real Git identity or GitHub-provided no-reply address. Review reports, screenshot content and staged file names before committing. Stop on unexpected files or credential flags.

```powershell
Set-Location -LiteralPath 'D:\Projects_new\twiggy-genie'
git status --short --branch
git remote
.venv/Scripts/python.exe scripts/check_public_files.py
if ($LASTEXITCODE) { throw 'Review public file flags before staging' }
git add -- .
git diff --cached --stat
git diff --cached --name-only
.venv/Scripts/python.exe scripts/check_public_files.py
if ($LASTEXITCODE) { throw 'Review staged files' }
```

After reviewing the staged snapshot, commit locally. Keep real dates and history.

```powershell
git commit -m "Prepare Twiggy Genie contest release"
git log -1 --oneline
```

3. **Publication requires owner approval.** After the official unlock, go to [GitHub New Repository](https://github.com/new). Select the approved owner, repository name `twiggy-genie` and Public. Leave README, license and gitignore initialization off. Verify visibility and the creation time. Follow [GitHub's existing-code workflow](https://docs.github.com/en/migrations/importing-source-code/using-the-command-line-to-import-source-code/adding-locally-hosted-code-to-github). For this workspace with no remote, run the following only when approved. If a remote now exists, inspect it before proceeding.

```powershell
$owner = Read-Host 'GitHub owner'
git remote add origin "https://github.com/$owner/twiggy-genie.git"
if ($LASTEXITCODE) { throw 'Check the existing remote' }
git push -u origin main
git rev-parse HEAD
git ls-remote origin refs/heads/main
```

Compare the two hashes. Verify anonymous access in a private browser and check the Actions run. No force-push or rewritten timestamps are needed.

## 2. Optional local Compose rehearsal

Start Docker Desktop with the Linux engine. Use a persistent, private `POSTGRES_PASSWORD` matching the existing volume if present, and a strong private `JWT_SECRET` in the ignored root `.env`. Free port 8001 with the managed stop script or set `API_PORT`. This stack runs PostgreSQL 16 and the API. Next runs separately.

```powershell
docker info
docker compose config --quiet
docker compose up -d --build --wait
docker compose ps
.venv/Scripts/python.exe scripts/mcp_smoke.py --base-url http://127.0.0.1:8001
docker compose restart api
docker compose up -d --wait
Invoke-RestMethod http://127.0.0.1:8001/ready
```

On 26 December Docker Desktop still reported a failed WSL bootstrap. The Docker backend log recorded a distribution copy blocked by a file in use. Save work in WSL first. Quit Docker Desktop and close applications using the Docker distribution. If safe to stop **all** WSL workloads, run `wsl.exe --shutdown` and reopen Docker Desktop. Otherwise schedule a Windows restart after saving work. Wait for `docker info` to return a server version before running Compose. Avoid factory reset, unregistering distributions or deleting volumes.

The database stays on the Compose network as `db:5432`. The API waits for database health, migrates, seeds, binds container port 8000 and exposes a loopback host port. Check a saved order with its original account after restarting. Preserve the named volume. Changing a password in the environment does not update a database that was already initialized.

## 3. Create the hosted services

### A. Neon PostgreSQL

1. Open [Neon](https://neon.com/docs/connect/connect-from-any-app), create a dedicated project on a no-cost plan if available and choose a region close to the Render service. Stop if prompted to authorize a charge.
2. Select the production branch and a database and role with schema creation rights. In **Connect**, turn connection pooling off for the direct connection. Keep TLS parameters including `sslmode=require`. Transfer the connection string privately to Render's `DATABASE_URL` field.
3. Neon needs no repository, build or start command. The API container applies migrations and seeds. After the API starts, check these read-only queries in Neon's SQL editor. Expect revision `0002_context`, 120 restaurants and 3,000 dishes.

```sql
SELECT version_num FROM alembic_version;
SELECT count(*) FROM restaurants;
SELECT count(*) FROM dishes;
```

### B. Render API and MCP

1. Open the Render dashboard and select **New → Blueprint**. Connect the approved GitHub repository, choose `main` and use the root [Blueprint](https://render.com/docs/blueprint-spec) file `render.yaml`. Use one web service. Check the displayed estimate before applying. The selected [Free instance can spin down after 15 minutes of inactivity](https://render.com/docs/free). Avoid changing to a paid plan without approval.
2. Use repository root `.`, Docker context `.`, Dockerfile `./backend/Dockerfile`. Leave the custom build and Docker Command fields empty. [Render builds the Dockerfile and runs its CMD](https://render.com/docs/docker). The install step is `pip install --no-cache-dir -r requirements.txt` inside `/app`. The health path is `/ready`. No local Docker engine is needed for this route.
3. Set the prompted secrets from the environment table below. Use your intended Vercel HTTPS origin for `CORS_ORIGINS`. If the frontend domain is unknown, use `https://pending.invalid` temporarily and replace it before testing. The existing Gemini key stays private. Supply it directly in Render's secret field. Never upload the local environment file. Keep the Blueprint-generated signing secret stable.
4. Review and apply only after deployment approval. The container runs this sequence automatically from `/app` with `PYTHONPATH=/app/backend`. Leave any pre-deploy override empty.

```sh
alembic -c backend/alembic.ini upgrade head && python backend/scripts/seed.py && exec uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}
```

5. Wait for a healthy service, copy the **actual** public HTTPS origin and open `/ready`. Verify the database counts. Use that origin for the frontend. Submit `POST /api/eval/token` and Streamable HTTP `/mcp` on the backend origin. See [the exact token payload](MCP_SETUP.md). Upstream code deployments are manual because automatic deploys are off.

### C. Vercel frontend

1. Choose **Add New → Project**, import the same repository and select production branch `main`. Set [Root Directory](https://vercel.com/docs/builds/configure-a-build) to `frontend`, framework Next.js, Node 22.x, install command `npm ci`, build command `npm run build`. Keep output directory automatic. Vercel manages start and routing. No custom server command or migrations are needed.
2. Under [Environment Variables](https://vercel.com/docs/environment-variables) set only the app variable `API_URL` for Production to the Render HTTPS origin, with no path, credentials, slash or localhost. If deploying previews, configure Preview separately. Deploy after approval. The [rewrite](https://vercel.com/docs/rewrites) maps `/commerce/*` to the origin during the build. Changing it requires a new deployment.
3. Copy the exact Vercel production origin from Domains. In Render → Environment replace `CORS_ORIGINS` with that origin, save and redeploy. No wildcard or trailing slash. Check both `/` and `/commerce/ready` from an anonymous browser. Disable any preview-only authentication on the intended contest production domain only with owner approval.

### Environment reference

| Scope | Variable | Value |
|---|---|---|
| Render | APP_ENV | production |
| Render | DATABASE_URL | private Neon connection string with sslmode=require or stronger |
| Render | JWT_SECRET | stable random secret of at least 32 characters, generated once by Blueprint |
| Render | CORS_ORIGINS | https://<frontend-host> with no trailing slash, comma-separate exact origins |
| Render | GEMINI_API_KEY | existing private provider secret |
| Render | LLM_PROVIDER / GEMINI_MODEL | gemini / gemini-3.5-flash-lite |
| Render | LLM_TIMEOUT_SECONDS | 30 |
| Render | MCP_TRANSPORT | streamable_http |
| Render | MCP_ALLOWED_HOSTS | optional exact additional API hostnames separated by commas, no scheme or path |
| Render | ACCESS_TOKEN_MINUTES / CONFIRMATION_MINUTES | 1440 / 5 |
| Render | ORDER_SIMULATION_SECONDS | 20 |
| Render | PORT | supplied by hosting |
| Vercel | API_URL | https://<api-host> with no path |

Leave `MCP_URL` unset for internal calls to the local service on the assigned port. External clients use the public API origin plus `/mcp`. The code also accepts the platform's `RENDER_EXTERNAL_HOSTNAME` or `RAILWAY_PUBLIC_DOMAIN`. Leave `LLM_MODEL`, `TWIGGY_DB_PASSWORD`, `TWIGGY_LOCAL_BUILD` and `TWIGGY_DIST` unset in hosted environments. The frontend receives no database, signing or provider credentials. Configure platform request limits on token, signup, login and chat routes, quota alerts, retention and database backups before opening public access. Keep the contest token route accessible.

## 4. Verify the assigned HTTPS origins

Run from the repository root with dependencies installed. Save deployment IDs, UTC time, public URLs, response statuses, sanitized traces and screenshots. Tests create isolated accounts and simulated orders and use model quota. HTTPS browser captures go to ignored `artifacts/browser-<hostname>/`. JSON summaries use host-specific names under `docs/reports/`. Review new evidence privately before committing it. Run against production origins with no trailing slash.

```powershell
$api="https://<api-host>"
$web="https://<frontend-host>"
Invoke-RestMethod "$api/health"
Invoke-RestMethod "$api/ready"
Invoke-RestMethod "$web/commerce/ready"
.venv/Scripts/python.exe scripts/mcp_smoke.py --base-url $api
.venv/Scripts/python.exe scripts/stream_check.py --api $api --web $web
.venv/Scripts/python.exe scripts/conversation.py $api --require-gemini
.venv/Scripts/python.exe evals/run_evals.py --base-url $api --limit 40 --require-gemini --delay 2
Push-Location frontend
$env:API_URL=$api
npm.cmd run typecheck
npm.cmd run build
node scripts/acceptance.mjs $web
node scripts/catalogue-check.mjs $web
Pop-Location
```

The stream check creates two disposable identities, one simulated order and one chat. It checks CORS, NDJSON events, isolation, the five ordered SSE statuses and arrival times on both routes. A buffered response fails the test. For manual inspection use a disposable authenticated session. Obtain an owned order ID from the same session. Use a private HTTP client with a Bearer header to GET `/api/orders/{id}/events` directly and through `/commerce/api/orders/{id}/events`. Verify `text/event-stream`, the first `order_status` event and later incremental delivery without buffering. Check chat NDJSON, CORS for the real origin, rejected foreign origins, token isolation, first-request latency after idle and persistent order history after an API restart. If any step fails, keep the release open, inspect request IDs, and roll back to the last compatible deployment without destroying the database.
