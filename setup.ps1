# One-time setup of Clawd's desktop app on Windows. Safe to run again. Needs no administrator rights and changes
# nothing outside %USERPROFILE%\.clawd-buddy.
#   powershell -NoProfile -ExecutionPolicy Bypass -File setup.ps1            set up
#   powershell -NoProfile -ExecutionPolicy Bypass -File setup.ps1 -Remove    take everything it made away again
param([switch]$Remove)
$ErrorActionPreference = 'Stop'
$own = Join-Path $env:USERPROFILE '.clawd-buddy'
$venv = Join-Path $own 'venv'
$python = Join-Path $venv 'Scripts\python.exe'
$main = Join-Path $PSScriptRoot 'app\main.py'

function Invoke-Step([string]$exe, [string[]]$arguments) {
    & $exe @arguments
    if ($LASTEXITCODE -ne 0) { throw "$exe $($arguments -join ' ') failed with exit code $LASTEXITCODE" }
}

if ($Remove) {
    if (Test-Path (Join-Path $own 'run')) { New-Item -ItemType File -Force (Join-Path $own 'run\quit') | Out-Null; Start-Sleep 2 }
    foreach ($name in 'venv', 'run', 'config.json', 'hidden') {
        $path = Join-Path $own $name
        if (Test-Path $path) { Remove-Item -Recurse -Force $path }
    }
    if ((Test-Path $own) -and -not (Get-ChildItem -Force $own)) { Remove-Item $own }
    Write-Output 'Removed. To take the add-on away too: claude plugin uninstall clawd-buddy@clawd-buddy'
    exit 0
}

New-Item -ItemType Directory -Force $own | Out-Null
if (Get-Command uv -ErrorAction SilentlyContinue) {
    Invoke-Step 'uv' @('venv', '--quiet', '--allow-existing', '--python', '>=3.10', $venv)
    Invoke-Step 'uv' @('pip', 'install', '--quiet', '--python', $python, 'PySide6-Essentials>=6.7,<7')
} else {
    $found = $null
    foreach ($try in @(@('py', '-3'), @('python'), @('python3'))) {
        if (-not (Get-Command $try[0] -ErrorAction SilentlyContinue)) { continue }
        $rest = @($try | Select-Object -Skip 1)
        # Without Python, Windows has a stand-in "python" that only opens the Store: it fails this check.
        try { & $try[0] @rest -c 'import sys; sys.exit(sys.version_info < (3, 10))' 2>$null } catch { continue }
        if ($LASTEXITCODE -eq 0) { $found = $try; break }
    }
    if (-not $found) {
        [Console]::Error.WriteLine("Clawd needs Python 3.10 or newer, or uv, and found neither.`n  winget install --id Python.Python.3.13 --scope user`nThen open a new terminal and run this again.")
        exit 2
    }
    $rest = @($found | Select-Object -Skip 1)
    Invoke-Step $found[0] ($rest + @('-m', 'venv', $venv))
    Invoke-Step $python @('-m', 'pip', 'install', '--quiet', '--disable-pip-version-check', 'PySide6-Essentials>=6.7,<7')
}
Invoke-Step $python @($main, '--check')
$json = @{ python = $python.Replace('\', '/') } | ConvertTo-Json -Compress
[IO.File]::WriteAllText((Join-Path $own 'config.json'), $json)
Write-Output 'Clawd is ready. Start a new Claude Code session, or run /reload-plugins in this one.'
