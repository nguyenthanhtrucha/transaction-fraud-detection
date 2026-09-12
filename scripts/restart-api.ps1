$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path -Parent $PSScriptRoot
$pidFile = Join-Path $projectRoot '.local\api.pid'
$expectedPython = Join-Path $projectRoot '.venv\Scripts\python.exe'
if (Test-Path -LiteralPath $pidFile) {
    $apiPid = [int](Get-Content -LiteralPath $pidFile)
    $process = Get-CimInstance Win32_Process -Filter "ProcessId = $apiPid"
    if ($process) {
        if ($process.ExecutablePath -ne $expectedPython -and $process.CommandLine -notlike "*$expectedPython*") {
            throw 'Saved PID does not belong to this hệ thống giám sát giao dịch và phát hiện gian lận project'
        }
        $children = Get-CimInstance Win32_Process -Filter "ParentProcessId = $apiPid"
        foreach ($child in $children) {
            if ($child.CommandLine -match 'uvicorn app.main:app' -and $child.CommandLine -match '--port 8001') {
                Stop-Process -Id $child.ProcessId -Force
            }
        }
        Stop-Process -Id $apiPid -Force -ErrorAction SilentlyContinue
    }
}
$newProcess = Start-Process -FilePath $expectedPython -ArgumentList '-X utf8 -m uvicorn app.main:app --host 127.0.0.1 --port 8001' -WorkingDirectory "$projectRoot\apps\api" -WindowStyle Hidden -PassThru -RedirectStandardOutput "$projectRoot\.local\api.log" -RedirectStandardError "$projectRoot\.local\api-error.log"
$newProcess.Id | Set-Content -LiteralPath $pidFile
Write-Output 'hệ thống giám sát giao dịch và phát hiện gian lận API restarted on 127.0.0.1:8001'
