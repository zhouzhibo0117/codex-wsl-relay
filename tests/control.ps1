#Requires -Version 5.1
# Test only the orchestrator against an isolated state file and fakes.
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
. (Join-Path $root 'windows\control.ps1')
$Distro = 'Demo'
$startup = 'fixture'
$runKey = 'test-only'
$runName = 'test'
$base = Join-Path ([IO.Path]::GetTempPath()) ([guid]::NewGuid().ToString())
$stateFile = Join-Path $base 'install.json'
$fixture = @{ listener=$false; login=$null; installed=$false; fail=$false; mode='mirrored' }
function Read-Targets { 'one.example,two.example' }
function Get-RelayListener { if ($fixture.listener) { 42 } }
function Start-Relay { $fixture.listener = $true }
function Stop-Relay { $fixture.listener = $false }
function Invoke-Linux { param($Command) $fixture.mode }
function Invoke-Hosts {
    param($Operation)
    if ($Operation -eq 'install') {
        if ($fixture.fail) { throw 'simulated install failure' }
        $fixture.installed = $true
    }
    if ($Operation -eq 'remove') {
        if (!$fixture.listener) { throw 'listener stopped too early' }
        $fixture.installed = $false
    }
}
function Get-LoginEntry { $fixture.login }
function Remove-LoginEntry { $fixture.login = $null }
function New-ItemProperty {
    param($LiteralPath, $Name, $PropertyType, $Value)
    if ($LiteralPath -ne $runKey) { throw 'unexpected key' }
    $fixture.login = $Value
}
function Assert-State([bool]$expected) {
    foreach ($value in @($fixture.installed, $fixture.listener, [bool]$fixture.login, (Test-Path -LiteralPath $stateFile))) {
        if ($value -ne $expected) { throw 'Unexpected controller state' }
    }
}

try {
    # Use an existing temporary directory as the fake Run key.
    $runKey = [IO.Path]::GetTempPath()
    $Action = 'Enable'
    Invoke-RelayControl
    Invoke-RelayControl
    Assert-State $true
    $Action = 'Disable'
    Invoke-RelayControl
    Invoke-RelayControl
    Assert-State $false
    $Action = 'Enable'
    $fixture.fail = $true
    try { Invoke-RelayControl; throw 'install unexpectedly succeeded' }
    catch { if ($_.Exception.Message -ne 'simulated install failure') { throw } }
    Assert-State $false
    $fixture.mode = 'nat'
    try { Invoke-RelayControl; throw 'expected preflight rejection' }
    catch { if ($_.Exception.Message -notmatch 'mirrored networking') { throw } }
    Assert-State $false
    Write-Output 'PASS: controller lifecycle, rollback and mode guard.'
} finally {
    if (Test-Path -LiteralPath $stateFile) { Remove-Item -LiteralPath $stateFile }
    if (Test-Path -LiteralPath $base) { [IO.Directory]::Delete($base) }
}
