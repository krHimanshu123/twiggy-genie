param([string]$BaseUrl="http://127.0.0.1:8001",[switch]$Gemini)
Set-Location -LiteralPath (Split-Path $PSScriptRoot -Parent)
$ErrorActionPreference="Stop"
$env:PYTHONPATH="backend"
python -m compileall -q backend/app backend/scripts scripts evals
if($LASTEXITCODE){throw "Compile failed"}
python -m pytest backend/tests -q
if($LASTEXITCODE){throw "Tests failed"}
python scripts/sync_food_images.py
if($LASTEXITCODE){throw "Image audit failed"}
npm.cmd --prefix frontend run typecheck
if($LASTEXITCODE){throw "Type check failed"}
$env:TWIGGY_DIST=".next-check"
$env:API_URL=$BaseUrl
$env:TWIGGY_LOCAL_BUILD="1"
npm.cmd --prefix frontend run build
if($LASTEXITCODE){throw "Build failed"}
python scripts/mcp_smoke.py --base-url $BaseUrl
if($LASTEXITCODE){throw "MCP failed"}
if($Gemini){python evals/run_evals.py --base-url $BaseUrl --require-gemini --delay 3}
else{python evals/run_evals.py --base-url $BaseUrl}
exit $LASTEXITCODE
