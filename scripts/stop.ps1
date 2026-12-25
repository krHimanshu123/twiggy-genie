param([int]$ApiPort=8001,[int]$WebPort=3000)
$ErrorActionPreference="Stop"
$marker=Join-Path (Split-Path $PSScriptRoot -Parent) "artifacts/dev-$ApiPort-$WebPort.json"
if(!(Test-Path -LiteralPath $marker)){Write-Output "No managed services found";return}
$records=Get-Content -LiteralPath $marker -Raw | ConvertFrom-Json
foreach($record in $records){
    $proc=Get-Process -Id $record.id -ErrorAction SilentlyContinue
    if($proc -and $proc.ProcessName -eq $record.name -and $proc.StartTime.ToUniversalTime().Ticks.ToString() -eq $record.start){
        taskkill.exe /PID $proc.Id /T /F
        if($LASTEXITCODE){throw "Stop failed for PID $($proc.Id)"}
    }
}
Remove-Item -LiteralPath $marker
