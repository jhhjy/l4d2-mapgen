# Update agent-workspace desktop 0.2.1-rc.2 -> 0.2.1-rc.3 from the already downloaded,
# signature-verified installer. The shell must be fully stopped before the NSIS upgrade can
# replace its files; stopping the shell also stops the dsh Host that owns the agent session.
# Started outside the agent sandbox (scheduled task, or WMI Win32_Process) with an optional
# delay so the requesting turn can finish first.
param(
    [int]$DelaySeconds = 0,
    [string]$Source = 'manual'
)

$ErrorActionPreference = 'Stop'

$root      = 'C:\Users\<user>\Documents\agent-workspace\default-workspace'
$log       = Join-Path $root 'tool\desktop-update-0.2.1-rc.3.log'
$lockPath  = Join-Path $root 'tool\desktop-update-0.2.1-rc.3.lock'
$installer = 'C:\Users\<user>\AppData\Local\@deepseek-aidsh-desktop-updater\pending\agent-workspace-0.2.1-rc.3-win-x64.exe'
$appDir    = 'C:\Users\<user>\AppData\Local\Programs\agent-workspace'
$exe       = Join-Path $appDir 'agent-workspace.exe'
$uninstall = 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall\1bf39983-50d0-5fe0-9ef4-cece76f67c5e'

function Write-Log([string]$message) {
    $line = '{0} [{1}] {2}' -f (Get-Date -Format 'yyyy-MM-dd HH:mm:ss'), $Source, $message
    Add-Content -LiteralPath $log -Value $line -Encoding UTF8
}

function Get-AppProcesses {
    $found = New-Object System.Collections.ArrayList
    foreach ($p in @(Get-Process -ErrorAction SilentlyContinue)) {
        $path = $null
        try { $path = $p.Path } catch { continue }
        if ($path -and $path.StartsWith($appDir, [System.StringComparison]::OrdinalIgnoreCase)) { [void]$found.Add($p) }
    }
    return $found.ToArray()
}

function Get-InstalledVersion {
    (Get-ItemProperty -LiteralPath $uninstall -Name DisplayVersion -ErrorAction SilentlyContinue).DisplayVersion
}

function Start-App {
    if (Test-Path -LiteralPath $exe) {
        try { Start-Process -FilePath $exe -WorkingDirectory $appDir; return $true } catch { return $false }
    }
    return $false
}

# Single-instance guard: only one updater may own the install at a time.
$lockStream = $null
try { $lockStream = [System.IO.File]::Open($lockPath, [System.IO.FileMode]::CreateNew, [System.IO.FileAccess]::Write, [System.IO.FileShare]::None) }
catch { Write-Log 'another update instance is already active; exiting'; exit 0 }

try {
    Write-Log ('=== desktop update 0.2.1-rc.2 -> 0.2.1-rc.3: start (delay ' + $DelaySeconds + 's)')
    if ($DelaySeconds -gt 0) {
        Start-Sleep -Seconds $DelaySeconds
        Write-Log 'delay elapsed'
    }

    $current = Get-InstalledVersion
    Write-Log ('installed version at start: ' + [string]$current)
    if ($current -eq '0.2.1-rc.3') {
        Write-Log 'already on 0.2.1-rc.3; nothing to do'
        Write-Log '=== SUCCESS (no-op)'
        exit 0
    }

    # 1. Take the app down. A normal close only hides to the tray, so this is a bounded kill:
    #    CloseMainWindow first, then forced termination of every process under the install dir
    #    (shell + node-mode Host + renderers).
    $before = Get-AppProcesses
    Write-Log ('app processes before quit: ' + (($before | ForEach-Object { '{0}({1})' -f $_.ProcessName, $_.Id }) -join ', '))
    foreach ($p in $before) { try { [void]$p.CloseMainWindow() } catch { } }
    Start-Sleep -Seconds 6
    for ($i = 0; $i -lt 20; $i++) {
        $left = Get-AppProcesses
        if ($left.Count -eq 0) { break }
        foreach ($p in $left) { try { Stop-Process -Id $p.Id -Force -ErrorAction Stop } catch { } }
        Start-Sleep -Milliseconds 700
    }
    Start-Sleep -Seconds 2
    $left = Get-AppProcesses
    if ($left.Count -gt 0) {
        foreach ($p in $left) { try { Stop-Process -Id $p.Id -Force -ErrorAction SilentlyContinue } catch { } }
        Start-Sleep -Seconds 3
        $left = Get-AppProcesses
    }
    if ($left.Count -gt 0) {
        throw ('desktop app still running: ' + (($left | ForEach-Object { '{0}({1})' -f $_.ProcessName, $_.Id }) -join ', '))
    }
    Write-Log 'desktop app fully stopped'

    # 2. Run the downloaded installer silently. electron-updater uses these arguments:
    #    /S silent, --updated update mode, --package-file so the installer removes the cache copy.
    if (-not (Test-Path -LiteralPath $installer)) { throw ('installer missing: ' + $installer) }
    Write-Log ('running installer silently: ' + $installer)
    $proc = Start-Process -FilePath $installer -ArgumentList @('/S', '--updated', ('--package-file=' + $installer)) -PassThru
    $null = Wait-Process -Id $proc.Id -Timeout 600 -ErrorAction SilentlyContinue
    $proc.Refresh()
    if (-not $proc.HasExited) { throw 'installer did not exit within 600s' }
    Write-Log ('installer exit code: ' + [string]$proc.ExitCode)

    # 3. Verify the upgrade actually landed.
    $version = $null
    for ($i = 0; $i -lt 60; $i++) {
        $version = Get-InstalledVersion
        if ($version -eq '0.2.1-rc.3') { break }
        Start-Sleep -Seconds 2
    }
    Write-Log ('installed version now: ' + [string]$version)
    if ($version -ne '0.2.1-rc.3') { throw ('version verification failed: ' + [string]$version) }

    Write-Log 'install verified: 0.2.1-rc.3'

    # 4. Clear the updater cache entries for the build we just installed, so the shell does not
    #    try to "install" the same version again on quit. Exact paths on purpose (no wildcards).
    $cacheDir   = 'C:\Users\<user>\AppData\Local\@deepseek-aidsh-desktop-updater\pending'
    $cacheFiles = @(
        (Join-Path $cacheDir 'update-info.json'),
        (Join-Path $cacheDir 'agent-workspace-0.2.1-rc.3-win-x64.exe')
    )
    foreach ($file in $cacheFiles) {
        if (Test-Path -LiteralPath $file) {
            try { Remove-Item -LiteralPath $file -Force -ErrorAction Stop; Write-Log ('cache removed: ' + $file) }
            catch { Write-Log ('cache remove failed: ' + $file + ' :: ' + $_.Exception.Message) }
        }
    }

    Write-Log ('relaunch: ' + [string](Start-App))
    Write-Log '=== SUCCESS'
}
catch {
    Write-Log ('=== FAILED: ' + $_.Exception.Message)
    Write-Log ('stack: ' + $_.ScriptStackTrace)
    $alive = Get-AppProcesses
    if ($alive.Count -eq 0) {
        Write-Log ('fallback relaunch of existing installation: ' + [string](Start-App))
    }
    Write-Log '=== END (failed)'
}
finally {
    if ($lockStream -ne $null) { $lockStream.Dispose() }
    Remove-Item -LiteralPath $lockPath -Force -ErrorAction SilentlyContinue
}
