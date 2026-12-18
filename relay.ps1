#Requires -Version 5.1
[CmdletBinding()]
param(
    [Parameter(Position = 0)]
    [ValidateSet('Enable','Disable','Start','Status','Check','Validate')]
    [string] $Action = 'Status',
    [string] $Distro
)
$ErrorActionPreference = 'Stop'
$env:WSL_UTF8 = '1'
$root = $PSScriptRoot
$main = Join-Path $root 'src\main.cjs'
$settings = Join-Path $root 'config.local.json'
if (!(Test-Path -LiteralPath $settings)) { $settings = Join-Path $root 'config.example.json' }
$base = Join-Path $env:LOCALAPPDATA 'CodexWslRelay'
$stateFile = Join-Path $base 'install.json'
$runKey = 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Run'
$runName = 'CodexWslRelay'
$startup = 'powershell.exe -NoProfile -NonInteractive -ExecutionPolicy RemoteSigned -WindowStyle Hidden -File "' + $PSCommandPath + '" Start'

. (Join-Path $root 'windows\control.ps1')

$mutex = [Threading.Mutex]::new($false, 'Local\CodexWslRelayControl')
try {
    try { $locked = $mutex.WaitOne(0) } catch [Threading.AbandonedMutexException] { $locked = $true }
    if (!$locked) { throw 'Another relay operation is in progress.' }
    Invoke-RelayControl
} finally {
    if ($locked) { $mutex.ReleaseMutex() }
    $mutex.Dispose()
}
