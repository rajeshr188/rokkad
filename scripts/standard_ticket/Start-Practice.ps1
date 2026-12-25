# Disposable local fixture. Keep these environment variables in this process only.
param([switch]$Smoke)
$ErrorActionPreference = "Stop"
Push-Location (Join-Path $PSScriptRoot "../..")
$previousHostName = $env:DB_HOST
$previousDatabase = $env:DB_MIGRATION_NAME
$previousSmoke = $env:ROKKAD_TICKET_SMOKE
try {
    if ([Net.NetworkInformation.IPGlobalProperties]::GetIPGlobalProperties().GetActiveTcpListeners().Port -contains 8786) {
        throw "Port 8786 is in use. Close the earlier practice session before starting another."
    }
    $env:DB_HOST = "127.0.0.1"
    $env:DB_MIGRATION_NAME = "rokkad_standard_practice_check"
    $env:ROKKAD_TICKET_SMOKE = if ($Smoke) { "1" } else { "0" }
    & .\.venv314\Scripts\python.exe manage.py test scripts.standard_ticket.practice.Practice.test_local_tickets --settings django_project.settings.test --keepdb --noinput
    if ($LASTEXITCODE -ne 0) { throw "Practice session ended with code $LASTEXITCODE." }
} finally {
    $env:DB_HOST = $previousHostName
    $env:DB_MIGRATION_NAME = $previousDatabase
    $env:ROKKAD_TICKET_SMOKE = $previousSmoke
    Pop-Location
}
