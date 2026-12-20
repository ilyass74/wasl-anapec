param([switch]$Full, [switch]$DatabaseOnly, [switch]$Rebuild)
$ErrorActionPreference = 'Stop'
Set-Location (Split-Path $PSScriptRoot -Parent)
if (!(Test-Path .env)) {
    $secret = [guid]::NewGuid().ToString('N')
    $size = if ($Full) { 'full' } else { 'small' }
    $encoder = if (Test-Path '.local/minilm/revision') { 'minilm' } else { 'lexical' }
    Set-Content .env "POSTGRES_PASSWORD=$secret`nDATASET_SIZE=$size`nMATCH_ENCODER=$encoder" -Encoding ASCII
}
if ($DatabaseOnly) {
    docker compose up -d --wait db
    exit $LASTEXITCODE
}

$image = docker image ls --quiet driss-ematching-web
if ($LASTEXITCODE) { exit $LASTEXITCODE }
$runtime = if ($image) { docker image inspect --format '{{index .Config.Labels "wasl.runtime"}}' driss-ematching-web }
if ($Rebuild -or !$image -or $runtime -ne 'orientation-v1') {
    docker compose build web
    if ($LASTEXITCODE) { exit $LASTEXITCODE }
}
if ((Test-Path model.joblib) -and (Test-Path model.sha256)) {
    docker compose -f docker-compose.yml -f infrastructure/with-model.yml up -d --no-build --wait
} else {
    docker compose up -d --no-build --wait
}
exit $LASTEXITCODE

