param([switch]$Postgres,[int]$Port=8765)
$ErrorActionPreference='Stop'
Set-Location (Split-Path $PSScriptRoot -Parent)
if (!(Test-Path '.venv/Scripts/python.exe')) {
    python -m venv .venv
    if ($LASTEXITCODE) {exit $LASTEXITCODE}
}
& .venv/Scripts/python.exe -m pip install -q -r requirements.txt
if ($LASTEXITCODE) {exit $LASTEXITCODE}
if ($Postgres) {
    & "$PSScriptRoot/start.ps1" -DatabaseOnly
    if ($LASTEXITCODE) {exit $LASTEXITCODE}
    $vars=Get-Content .env | ConvertFrom-StringData
    $env:DATABASE_URL="postgresql+psycopg://ematching:$($vars.POSTGRES_PASSWORD)@127.0.0.1:55437/ematching"
    $env:DATASET_SIZE=$vars.DATASET_SIZE
}
& .venv/Scripts/python.exe -m uvicorn backend.app.main:app --host 127.0.0.1 --port $Port

