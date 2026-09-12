$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path -Parent $PSScriptRoot
$python = Join-Path $projectRoot '.venv\Scripts\python.exe'
$pidFile = Join-Path $projectRoot '.local\worker.pid'
if (Test-Path -LiteralPath $pidFile) {
    $savedId = [int](Get-Content -LiteralPath $pidFile)
    $running = Get-CimInstance Win32_Process -Filter "ProcessId = $savedId"
    if ($running) {
        if ($running.CommandLine -notlike '*app.worker*' -or
            ($running.ExecutablePath -ne $python -and $running.CommandLine -notlike "*$python*")) {
            throw 'Saved worker PID belongs to another process; refusing to stop it'
        }
        foreach ($child in (Get-CimInstance Win32_Process -Filter "ParentProcessId = $savedId")) {
            if ($child.CommandLine -like '*app.worker*') {
                Stop-Process -Id $child.ProcessId -Force
            }
        }
        Stop-Process -Id $savedId -Force -ErrorAction SilentlyContinue
    }
}
& "$PSScriptRoot\start-worker.ps1"
