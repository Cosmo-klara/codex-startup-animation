[CmdletBinding()]
param([switch]$Uninstall)

$ErrorActionPreference = 'Stop'
$pluginRoot = Split-Path -Parent $PSScriptRoot
$launcher = Join-Path $pluginRoot 'CodexWhaleIntro.exe'
$startupFolder = [Environment]::GetFolderPath('Startup')
$shortcutPath = Join-Path $startupFolder 'CodexWhaleIntro-NativeStartup.lnk'
$watcherName = 'Local\CodexWhaleIntroWatcher'

function Test-WatcherRunning {
    $watcher = $null
    if ([Threading.Mutex]::TryOpenExisting($watcherName, [ref]$watcher)) {
        $watcher.Dispose()
        return $true
    }
    return $false
}

if (-not (Test-Path -LiteralPath $launcher -PathType Leaf)) {
    throw "Launcher not found at $launcher."
}

$null = Start-Process -FilePath $launcher -ArgumentList '--stop-watcher' -WindowStyle Hidden -Wait
$deadline = [DateTime]::UtcNow.AddSeconds(5)
while ((Test-WatcherRunning) -and [DateTime]::UtcNow -lt $deadline) {
    Start-Sleep -Milliseconds 100
}
if (Test-WatcherRunning) {
    throw 'The startup watcher did not exit.'
}

if ($Uninstall) {
    if (Test-Path -LiteralPath $shortcutPath) {
        Remove-Item -LiteralPath $shortcutPath
    }
    Write-Output 'Codex native startup watcher disabled.'
    return
}

if (-not (Get-AppxPackage -Name OpenAI.Codex)) {
    throw 'The Microsoft Store version of ChatGPT / Codex is not installed for this user.'
}
if (-not (Test-Path -LiteralPath (Join-Path $pluginRoot 'assets/intro.mp4') -PathType Leaf)) {
    throw 'Missing assets/intro.mp4.'
}

$process = Start-Process -FilePath $launcher -ArgumentList '--watch' -WorkingDirectory $pluginRoot -WindowStyle Hidden -PassThru
$deadline = [DateTime]::UtcNow.AddSeconds(5)
while (-not (Test-WatcherRunning) -and -not $process.HasExited -and [DateTime]::UtcNow -lt $deadline) {
    Start-Sleep -Milliseconds 100
}
if (-not (Test-WatcherRunning)) {
    throw 'The startup watcher failed to start.'
}

$shell = New-Object -ComObject WScript.Shell
$shortcut = $shell.CreateShortcut($shortcutPath)
$shortcut.TargetPath = $launcher
$shortcut.Arguments = '--watch'
$shortcut.WorkingDirectory = $pluginRoot
$shortcut.Description = 'Play the Saki intro when the Microsoft Store Codex app cold-starts.'
$shortcut.Save()

Write-Output "Codex native startup watcher enabled for the current user (PID $($process.Id))."
Write-Output $shortcutPath
