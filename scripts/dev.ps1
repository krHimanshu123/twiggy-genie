param([int]$ApiPort=8001,[int]$WebPort=3000,[string]$Model="gemini-3.5-flash-lite",[switch]$Offline,[ValidateSet("local","check")][string]$Built)
$ErrorActionPreference="Stop"
$root=Split-Path $PSScriptRoot -Parent
Set-Location -LiteralPath $root
$log=New-Item -ItemType Directory -Force -Path "artifacts"
$marker=Join-Path $log.FullName "dev-$ApiPort-$WebPort.json"
if(Test-Path -LiteralPath $marker){
    foreach($record in (Get-Content -Raw -LiteralPath $marker | ConvertFrom-Json)){
        $prior=Get-Process -Id $record.id -ErrorAction SilentlyContinue
        if($prior -and $prior.ProcessName -eq $record.name -and $prior.StartTime.ToUniversalTime().Ticks.ToString() -eq $record.start){
            throw "Use scripts/stop.ps1 with these ports before restarting."
        }
    }
    # A previous boot left only an expired marker. Overwrite it on successful launch.
}
$python=if(Test-Path -LiteralPath ".venv/Scripts/python.exe"){ Join-Path $root ".venv/Scripts/python.exe" }else{"python"}
if($ApiPort -eq $WebPort){throw "Choose distinct ports."}
foreach($port in @($ApiPort,$WebPort)){
    $listener=[Net.Sockets.TcpListener]::new([Net.IPAddress]::Loopback,$port)
    try{$listener.Start()}catch{throw "Port $port is unavailable. Stop its owning terminal or choose -ApiPort and -WebPort."}finally{$listener.Stop()}
}
if(!(Test-Path frontend/node_modules/next/dist/bin/next)){throw "Run npm.cmd ci --prefix frontend"}
$env:PYTHONPATH="backend"
$env:MCP_URL="http://127.0.0.1:$ApiPort/mcp"
$env:API_URL="http://127.0.0.1:$ApiPort"
$env:LLM_MODEL=$Model
if($Offline){$env:LLM_PROVIDER="none"}
$webCommand="dev"
if($Built){
    $webCommand="start"
    $env:TWIGGY_LOCAL_BUILD="1"
    $env:TWIGGY_DIST=".next-$Built"
    $dir=Join-Path "$root/frontend" $env:TWIGGY_DIST
    if(!(Test-Path -LiteralPath "$dir/BUILD_ID")){throw "Build $env:TWIGGY_DIST first. See README.md."}
    $routes=Get-Content -Raw -LiteralPath "$dir/routes-manifest.json" | ConvertFrom-Json
    $proxy=$routes.rewrites.afterFiles | Where-Object { $_.source -eq "/commerce/:path*" }
    if($proxy.destination -ne "$env:API_URL/:path*"){throw "Rebuild $env:TWIGGY_DIST for the selected API port."}
}elseif($WebPort -ne 3000){$env:TWIGGY_DIST=".next-dev-$WebPort"}
& $python -m alembic -c backend/alembic.ini upgrade head
if($LASTEXITCODE){throw "Migration failed"}
& $python backend/scripts/seed.py
if($LASTEXITCODE){throw "Seeding failed"}
$started=@()
function Start-TwiggyProcess($program,$arguments,$folder,$label){
    $proc=Start-Process -FilePath $program -ArgumentList $arguments -WorkingDirectory $folder -WindowStyle Hidden -PassThru -RedirectStandardOutput "$root/artifacts/$label.log" -RedirectStandardError "$root/artifacts/$label.err.log"
    return @{id=$proc.Id;name=$proc.ProcessName;start=$proc.StartTime.ToUniversalTime().Ticks.ToString()}
}
function Wait-TwiggyService($url,$record){
    for($i=0;$i -lt 45;$i++){
        if(!(Get-Process -Id $record.id -ErrorAction SilentlyContinue)){break}
        try{
            $result=Invoke-WebRequest -UseBasicParsing -Uri $url -TimeoutSec 6
            if($result.StatusCode -eq 200){return}
        }catch{Start-Sleep -Milliseconds 500}
    }
    throw "Startup failed at $url. See artifacts/*.err.log"
}
try{
    $started+=Start-TwiggyProcess $python @("-m","uvicorn","app.main:app","--app-dir","backend","--host","127.0.0.1","--port",$ApiPort) $root "api-$ApiPort"
    ConvertTo-Json -InputObject $started | Set-Content -LiteralPath $marker
    Wait-TwiggyService "$env:API_URL/ready" $started[0]
    $started+=Start-TwiggyProcess "node" @("node_modules/next/dist/bin/next",$webCommand,"-H","127.0.0.1","-p",$WebPort) "$root/frontend" "web-$WebPort"
    ConvertTo-Json -InputObject $started | Set-Content -LiteralPath $marker
    Wait-TwiggyService "http://127.0.0.1:$WebPort/" $started[1]
    Write-Output "Web http://127.0.0.1:$WebPort  API $env:API_URL  MCP $env:MCP_URL"
}catch{
    & "$PSScriptRoot/stop.ps1" -ApiPort $ApiPort -WebPort $WebPort
    throw
}
