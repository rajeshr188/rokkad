param(
    [Parameter(Mandatory = $true)][string]$DatabaseName,
    [Parameter(Mandatory = $true)][int]$WorkspaceId,
    [Parameter(Mandatory = $true)][int]$TesterId,
    [ValidateRange(1024, 65535)][int]$Port = 8086
)
$ErrorActionPreference = 'Stop'
if ($DatabaseName -notmatch '^rokkad_baseline_rehearsal_surepass_[a-z0-9_]+$') {
    throw 'Select the prepared Surepass self-test database.'
}
if ($WorkspaceId -lt 1 -or $TesterId -lt 1) { throw 'Select the prepared Workspace and tester.' }
# Windows can let two development servers bind the same port, leaving the browser
# connected to stale code. Check before changing passwords or asking for a token.
$selfTestListeners = [System.Net.NetworkInformation.IPGlobalProperties]::GetIPGlobalProperties().GetActiveTcpListeners()
if ($selfTestListeners | Where-Object { $_.Port -eq $Port }) {
    throw "Port $Port is already in use. Stop the existing test server with Ctrl+C before starting another."
}
$selfTestRoot = Split-Path -Parent $PSScriptRoot
$selfTestPython = Join-Path $selfTestRoot '.venv314\Scripts\python.exe'
Set-Location -LiteralPath $selfTestRoot
$selfTestKeys = @('ROKKAD_REHEARSAL_DB_NAME', 'DB_MIGRATION_NAME',
    'SUREPASS_SANDBOX_WORKSPACE_IDS', 'SUREPASS_SANDBOX_TESTER_IDS', 'SUREPASS_SANDBOX_TOKEN')
$selfTestPrevious = @{}
foreach ($key in $selfTestKeys) { $selfTestPrevious[$key] = [Environment]::GetEnvironmentVariable($key, 'Process') }
try {
    $env:ROKKAD_REHEARSAL_DB_NAME = $DatabaseName
    $env:DB_MIGRATION_NAME = $DatabaseName
    $env:SUREPASS_SANDBOX_WORKSPACE_IDS = [string]$WorkspaceId
    $env:SUREPASS_SANDBOX_TESTER_IDS = [string]$TesterId
    $env:SUREPASS_SANDBOX_TOKEN = ''
    Write-Host 'Choose a local password for the prepared surepass-self-test user (not your DigiLocker PIN).'
    & $selfTestPython manage.py changepassword surepass-self-test --settings django_project.settings.migration
    if ($LASTEXITCODE -ne 0) { throw 'Could not set the local self-test password.' }
    $selfTestSecureToken = Read-Host 'Paste the Surepass SANDBOX bearer token (hidden)' -AsSecureString
    $selfTestPointer = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($selfTestSecureToken)
    try {
        $env:SUREPASS_SANDBOX_TOKEN = [Runtime.InteropServices.Marshal]::PtrToStringBSTR($selfTestPointer)
    } finally {
        [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($selfTestPointer)
        $selfTestSecureToken.Dispose()
    }
    if ([string]::IsNullOrWhiteSpace($env:SUREPASS_SANDBOX_TOKEN)) { throw 'Sandbox token is required.' }
    Write-Host "Open http://127.0.0.1:$Port/ and sign in as surepass-self-test."
    Write-Host 'Use only your own DigiLocker account. Close this terminal with Ctrl+C after the test.'
    # --insecure serves static assets on loopback while DEBUG remains false.
    & $selfTestPython manage.py runserver "127.0.0.1:$Port" --noreload --insecure --settings django_project.settings.surepass_self_test
} finally {
    foreach ($key in $selfTestKeys) { [Environment]::SetEnvironmentVariable($key, $selfTestPrevious[$key], 'Process') }
}
