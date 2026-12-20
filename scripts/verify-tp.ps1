param([string]$JMeter = 'jmeter.bat', [int]$Port = 8783)
$ErrorActionPreference = 'Stop'
Set-Location (Split-Path $PSScriptRoot -Parent)
$python = (Resolve-Path .venv/Scripts/python.exe).Path
if ($JMeter -eq 'jmeter.bat' -and (Test-Path .local/tools/apache-jmeter-5.6.3/bin/jmeter.bat)) {
    $JMeter = (Resolve-Path .local/tools/apache-jmeter-5.6.3/bin/jmeter.bat).Path
}
function Invoke-WaslCheck {
    param([string[]]$Arguments)
    & $python @Arguments
    if ($LASTEXITCODE -ne 0) { throw "Échec de la commande Python $Arguments" }
}
$run = Join-Path (Get-Location) ('.local/verification-' + (Get-Date -Format 'yyyyMMdd-HHmmss'))
New-Item -ItemType Directory -Path $run -Force | Out-Null
Invoke-WaslCheck @('-m','ruff','check','.')
Invoke-WaslCheck @('-m','black','--check','.')
Invoke-WaslCheck @('-m','pytest','-q','--cov','--cov-fail-under=80','--cov-report=term','--cov-report=xml','--junitxml=pytest-report.xml')
Invoke-WaslCheck @('-m','ai.train')
Copy-Item coverage.xml,pytest-report.xml,training.json,model.sha256 -Destination $run
$previous = $env:DATABASE_URL
$previousHeap = $env:HEAP
$server = $null
try {
    $env:DATABASE_URL = 'sqlite:///' + (Join-Path $run 'test.db').Replace('\','/')
    $env:HEAP = '-Xms64m -Xmx256m -XX:MaxMetaspaceSize=192m'
    $url = "http://127.0.0.1:$Port"
    $server = Start-Process -FilePath $python -ArgumentList @('-m','uvicorn','backend.app.main:app','--host','127.0.0.1','--port',$Port) -WindowStyle Hidden -PassThru -RedirectStandardError "$run/api.log" -RedirectStandardOutput "$run/access.log"
    for ($attempt=0; $attempt -lt 60; $attempt++) {
        if ($server.HasExited) { throw "Démarrage impossible. Voir $run/api.log" }
        try {
            $health = Invoke-RestMethod "$url/health" -TimeoutSec 3
            if ($health.status -eq 'UP') {break}
        } catch { Start-Sleep -Seconds 1 }
    }
    if ($server.HasExited -or $health.status -ne 'UP') { throw 'API indisponible.' }
    Invoke-WaslCheck @('scripts/smoke.py',$url,'model.sha256')
    & $JMeter -n -t performance/test.jmx "-Jport=$Port" -l "$run/results.jtl" -e -o "$run/jmeter-report" -j "$run/jmeter.log"
    if ($LASTEXITCODE -ne 0) { throw 'Échec de JMeter.' }
    Invoke-WaslCheck @('performance/check_results.py',"$run/results.jtl")
    Write-Output "Contrôles locaux réussis. Rapports dans $run"
} finally {
    if ($server -and !$server.HasExited) {
        $server.Kill($true)
        $server.WaitForExit()
    }
    $env:DATABASE_URL = $previous
    $env:HEAP = $previousHeap
}
