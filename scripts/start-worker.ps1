$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path -Parent $PSScriptRoot
$python = Join-Path $projectRoot '.venv\Scripts\python.exe'
$pidFile = Join-Path $projectRoot '.local\worker.pid'
$workerAlreadyRunning = $false
if (Test-Path -LiteralPath $pidFile) {
    $savedId = [int](Get-Content -LiteralPath $pidFile)
    # Get-CimInstance can be denied in a normal non-admin Windows shell even
    # for the current user's process. The venv executable is project-specific,
    # so it is sufficient to avoid starting a duplicate worker here.
    $running = Get-Process -Id $savedId -ErrorAction SilentlyContinue
    if ($running -and $running.Path -eq $python) {
        $workerAlreadyRunning = $true
    }
    if (-not $workerAlreadyRunning) {
        Remove-Item -LiteralPath $pidFile -Force -ErrorAction SilentlyContinue
    }
}
if ($workerAlreadyRunning) {
    Write-Output 'hệ thống giám sát giao dịch và phát hiện gian lận worker already running'
} else {
    $worker = Start-Process -FilePath $python -ArgumentList '-X utf8 -m app.worker' -WorkingDirectory "$projectRoot\apps\api" -WindowStyle Hidden -PassThru -RedirectStandardOutput "$projectRoot\.local\worker.log" -RedirectStandardError "$projectRoot\.local\worker-error.log"
    $worker.Id | Set-Content -LiteralPath $pidFile
    Write-Output 'hệ thống giám sát giao dịch và phát hiện gian lận worker started; see .local/worker-error.log'
}
