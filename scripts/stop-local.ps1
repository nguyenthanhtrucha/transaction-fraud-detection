# Stop the processes started by start-local.ps1 (simulator, web console, API, worker).
# Only PIDs recorded in .local\*.pid that still belong to this project's Python or
# Node are stopped. PostgreSQL and the shared tmfd-redis container keep running.
$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path -Parent $PSScriptRoot
$owners = @((Join-Path $projectRoot '.venv\Scripts\python.exe'), 'C:\Program Files\nodejs\node.exe')
$nodeCommand = Get-Command 'node' -ErrorAction SilentlyContinue
if ($nodeCommand -and $owners -notcontains $nodeCommand.Source) { $owners += $nodeCommand.Source }
foreach ($name in 'simulator', 'web', 'api', 'worker') {
    $pidFile = Join-Path $projectRoot ".local\$name.pid"
    if (-not (Test-Path -LiteralPath $pidFile)) { continue }
    $savedId = [int](Get-Content -LiteralPath $pidFile)
    $process = Get-Process -Id $savedId -ErrorAction SilentlyContinue
    if ($process -and $owners -contains $process.Path) {
        Stop-Process -Id $savedId -Force
        Write-Output "Stopped hệ thống giám sát giao dịch và phát hiện gian lận $name (PID $savedId)"
    } elseif ($process) {
        Write-Warning "PID $savedId in $name.pid is not a hệ thống giám sát giao dịch và phát hiện gian lận process; left running"
    }
    Remove-Item -LiteralPath $pidFile -Force
}
