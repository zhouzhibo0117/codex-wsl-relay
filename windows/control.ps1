function Read-Targets {
    $csv = & node.exe $main $settings --hosts
    if ($LASTEXITCODE -ne 0 -or !$csv) { throw 'Invalid configuration.' }
    return $csv.Trim()
}

function Get-RelayListener {
    $listeners = @(Get-NetTCPConnection -State Listen -LocalPort 443 -ErrorAction SilentlyContinue |
        Where-Object { $_.LocalAddress -in '127.0.0.1','0.0.0.0','::' })
    foreach ($listener in $listeners) {
        $proc = Get-CimInstance Win32_Process -Filter "ProcessId=$($listener.OwningProcess)"
        if ($listener.LocalAddress -ne '127.0.0.1' -or $proc.Name -ne 'node.exe' -or
            !$proc.CommandLine -or !$proc.CommandLine.Contains('"' + $main + '"')) {
            throw 'Port 443 has a different owner. No process was stopped.'
        }
        return $proc.ProcessId
    }
}

function Start-Relay {
    if (Get-RelayListener) { return }
    $node = (Get-Command node.exe -CommandType Application | Select-Object -First 1).Source
    $arguments = '"' + $main + '" "' + $settings + '"'
    $child = Start-Process -FilePath $node -ArgumentList $arguments -WindowStyle Hidden -PassThru
    try {
        for ($i = 0; $i -lt 20; $i++) {
            Start-Sleep -Milliseconds 200
            if ($child.HasExited) { break }
            if ((Get-RelayListener) -eq $child.Id) { return }
        }
        throw 'Relay did not start. Verify Node.js, configuration, and port 443.'
    } catch {
        if (!$child.HasExited) { $child.Kill() }
        throw
    }
}

function Stop-Relay {
    $processId = Get-RelayListener
    if ($processId) { Stop-Process -Id $processId -ErrorAction Stop }
}

function Invoke-Linux {
    param([string[]]$Command, [switch]$AsRoot)
    $options = @('-d', $Distro)
    if ($AsRoot) { $options += @('-u', 'root') }
    & wsl.exe @options --exec @Command
    if ($LASTEXITCODE -ne 0) { throw "WSL command failed ($($Command[0])). See output above." }
}

function Invoke-Hosts {
    param([string]$Operation)
    $source = Join-Path $root 'linux\hosts.py'
    $path = Invoke-Linux -Command @('wslpath','-a','-u',$source)
    if (!$path -or !$path.StartsWith('/')) { throw 'Cannot locate the Linux helper.' }
    $cmd = @('/usr/bin/python3','-I','-B',$path.Trim(),$Operation)
    if ($Operation -ne 'remove') { $cmd += $targets }
    Invoke-Linux -AsRoot -Command $cmd
}

function Get-LoginEntry {
    return (Get-ItemProperty -LiteralPath $runKey -Name $runName -ErrorAction SilentlyContinue).$runName
}

function Remove-LoginEntry {
    if ((Get-LoginEntry) -eq $startup) {
        Remove-ItemProperty -LiteralPath $runKey -Name $runName
    }
}

function Invoke-RelayControl {
    if ($Action -eq 'Validate') {
        $null = Read-Targets
        Write-Output 'Configuration valid.'
        return
    }
    $state = $null
    if (Test-Path -LiteralPath $stateFile) {
        $state = Get-Content -LiteralPath $stateFile -Raw -Encoding UTF8 | ConvertFrom-Json
        if ($state.root -ne $root) { throw 'Disable the other checkout before switching installations.' }
        if ($Distro -and $state.distro -ne $Distro) { throw 'Disable the current distribution first.' }
        $Distro = $state.distro
    }
    if ($Action -eq 'Status') {
        Write-Output "Installed: $([bool]$state) | Listening: $([bool](Get-RelayListener)) | Login: $((Get-LoginEntry) -eq $startup)"
        return
    }
    if ($Action -eq 'Disable') {
        if (!$state) { Write-Output 'Already disabled.'; return }
        # Remove mappings first so a failing distro cannot be left pointing at a dead listener.
        Invoke-Hosts remove
        Remove-LoginEntry
        Stop-Relay
        Remove-Item -LiteralPath $stateFile
        Write-Output 'Disabled. WSL networking and unrelated entries were preserved.'
        return
    }
    if (!$state -and $Action -ne 'Enable') { throw 'Run Enable first.' }
    $targets = Read-Targets
    if ($state -and $state.hosts -ne $targets) { throw 'Configuration changed. Disable, then enable again.' }
    if ($Action -eq 'Start') { Start-Relay; return }
    if ($Action -eq 'Check') {
        if (!(Get-RelayListener)) { throw 'Relay is not running.' }
        if ((Get-LoginEntry) -ne $startup) { throw 'Missing login entry. Run Enable again.' }
        $path = Invoke-Linux -Command @('wslpath','-a','-u',(Join-Path $root 'linux\check.py'))
        Invoke-Linux -Command @('/usr/bin/python3','-I','-B',$path.Trim(),$targets)
        return
    }
    if (!$Distro) {
        $Distro = & wsl.exe --exec printenv WSL_DISTRO_NAME
        if ($LASTEXITCODE -ne 0 -or !$Distro) { throw 'Specify -Distro with a WSL distribution name.' }
        $Distro = $Distro.Trim()
    }
    if ($Distro -match '^(-|docker-desktop)' -or $Distro -match '[\r\n"]') { throw 'Select a Linux development distro.' }
    $mode = Invoke-Linux -Command @('wslinfo','--networking-mode')
    if ($mode.Trim() -ne 'mirrored') { throw 'WSL mirrored networking is required. See docs/usage.md.' }
    if ($startup.Length -gt 260 -or $startup.Contains('%')) { throw 'Use a shorter path without percent signs.' }
    $priorLogin = Get-LoginEntry
    if ($priorLogin -and $priorLogin -ne $startup) { throw 'An unrelated login entry exists. Disable the old installation first.' }
    Invoke-Hosts preflight
    $alreadyRunning = [bool](Get-RelayListener)
    New-Item -ItemType Directory -Path $base -Force | Out-Null
    try {
        Start-Relay
        if (!$state) {
            @{root=$root; distro=$Distro; hosts=$targets} | ConvertTo-Json |
                Set-Content -LiteralPath $stateFile -Encoding UTF8
        }
        if (!$priorLogin) {
            if (!(Test-Path -LiteralPath $runKey)) { New-Item -Path $runKey | Out-Null }
            New-ItemProperty -LiteralPath $runKey -Name $runName -PropertyType String -Value $startup | Out-Null
        }
        Invoke-Hosts install
    } catch {
        if (!$priorLogin) { Remove-LoginEntry }
        if (!$state) { Remove-Item -LiteralPath $stateFile -ErrorAction SilentlyContinue }
        if (!$alreadyRunning) { Stop-Relay }
        throw
    }
    Write-Output 'Enabled. Run Check to verify TLS from WSL.'
}
