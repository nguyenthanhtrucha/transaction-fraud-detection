param([switch]$OpenEditor)
$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path -Parent $PSScriptRoot
$apiDir = Join-Path $projectRoot 'apps\api'
$webDir = Join-Path $projectRoot 'apps\web'
$localDir = Join-Path $projectRoot '.local'
New-Item -ItemType Directory -Force -Path $localDir | Out-Null
$python = Join-Path $projectRoot '.venv\Scripts\python.exe'
$envFile = Join-Path $apiDir '.env'
$demoKeyFile = Join-Path $localDir 'live-demo-api-key.txt'
$demoPasswordFile = Join-Path $localDir 'demo-password.txt'
if (-not (Test-Path -LiteralPath $envFile)) {
    throw 'apps\api\.env is missing. Run scripts\setup_windows.ps1, then set DATABASE_URL in apps\api\.env.'
}
# The simulator is a local source system. It has a distinct key so it never
# overwrites the credential used by another ingestion integration.
& $python -X utf8 "$apiDir\cli\ensure_demo_ingestion_key.py" --env-file $envFile --key-file $demoKeyFile
if ($LASTEXITCODE -ne 0) { throw 'Could not prepare local live-demo credential.' }
# Password for demo accounts created by the seed: from DEMO_USER_PASSWORD, else a random
# one kept in .local (never in the repository). Existing accounts keep their password.
if (-not $env:DEMO_USER_PASSWORD) {
    if (-not (Test-Path -LiteralPath $demoPasswordFile)) {
        $bytes = New-Object byte[] 12
        [System.Security.Cryptography.RandomNumberGenerator]::Create().GetBytes($bytes)
        $generated = 'TMFD-' + [Convert]::ToBase64String($bytes).Replace('+', 'A').Replace('/', 'b')
        [System.IO.File]::WriteAllText($demoPasswordFile, $generated, (New-Object System.Text.UTF8Encoding $false))
    }
    $env:DEMO_USER_PASSWORD = (Get-Content -LiteralPath $demoPasswordFile -Raw).Trim()
}
$pgReady = Get-Command 'pg_isready' -ErrorAction SilentlyContinue
if (-not $pgReady) {
    $pgReady = Get-ChildItem 'C:\Program Files\PostgreSQL\*\bin\pg_isready.exe' -ErrorAction SilentlyContinue |
        Sort-Object { [int]$_.Directory.Parent.Name } -Descending | Select-Object -First 1
}
if (-not $pgReady) { throw 'Không tìm thấy pg_isready. Cài PostgreSQL 16+ hoặc thêm thư mục bin vào PATH.' }
$pgReadyPath = if ($pgReady.Source) { $pgReady.Source } else { $pgReady.FullName }
& $pgReadyPath -h 127.0.0.1 -p 5432 | Out-Null
if ($LASTEXITCODE -ne 0) {
    throw 'PostgreSQL is not available on 127.0.0.1:5432. Start the PostgreSQL service first.'
}
function Test-Endpoint([string]$url) {
    # First request after loading a large seeded database can exceed two
    # seconds on a development laptop; do not start a duplicate process.
    try { return (Invoke-WebRequest $url -UseBasicParsing -TimeoutSec 10).StatusCode -eq 200 }
    catch { return $false }
}
# Login and the console only need PostgreSQL. Redis powers the worker, the live
# simulator and realtime alerts, so a missing Redis degrades those instead of
# blocking the API from starting at all.
$redisUp = Test-NetConnection -ComputerName 127.0.0.1 -Port 56379 -InformationLevel Quiet -WarningAction SilentlyContinue
# Use the Redis container from Docker Desktop when it is available.
$dockerCommand = Get-Command 'docker' -ErrorAction SilentlyContinue
$docker = if ($dockerCommand) { $dockerCommand.Source } else { 'C:\Program Files\Docker\Docker\resources\bin\docker.exe' }
if (-not $redisUp -and (Test-Path -LiteralPath $docker)) {
    & $docker version --format '{{.Server.Version}}' 2>$null | Out-Null
    if ($LASTEXITCODE -eq 0) {
        if (& $docker ps -a --filter 'name=^tmfd-redis$' --format '{{.Names}}') {
            & $docker start tmfd-redis | Out-Null
        } else {
            & $docker run -d --name tmfd-redis --restart unless-stopped -p 127.0.0.1:56379:6379 -v tmfd_local_redis:/data redis:7.4-alpine redis-server --appendonly yes --appendfsync everysec --maxmemory-policy noeviction | Out-Null
        }
        for ($i = 0; $i -lt 20 -and -not $redisUp; $i++) {
            Start-Sleep -Milliseconds 500
            $redisUp = Test-NetConnection -ComputerName 127.0.0.1 -Port 56379 -InformationLevel Quiet -WarningAction SilentlyContinue
        }
    }
}
if (-not $redisUp) {
    Write-Warning 'Redis is not available on 127.0.0.1:56379. Starting API + web console only; worker, live simulator and realtime alerts are disabled. Start Docker Desktop (container tmfd-redis) or use Docker Compose to enable them.'
}
# database/ is a top-level package, so migrations and its modules run from the repo root.
Push-Location $projectRoot
try {
    & $python -m alembic -c "$projectRoot\database\alembic.ini" upgrade head
    if ($LASTEXITCODE -ne 0) { throw 'Database migration failed' }
    # Dữ liệu demo: seed nhân sự + watchlist FATF, rồi sinh lịch sử 30 ngày và chấm điểm
    # bằng rule engine — chỉ khi database chưa có khách hàng; không xoá dữ liệu nào.
    & $python -X utf8 -m database.scripts.reset_demo_db --if-empty
    if ($LASTEXITCODE -ne 0) { throw 'Demo database seed failed' }
} finally { Pop-Location }
if ($redisUp) {
    # Keep this inline: invoking the helper script can terminate the calling
    # script early under some Windows execution-policy configurations.
    $workerPidFile = Join-Path $localDir 'worker.pid'
    $workerRunning = $false
    if (Test-Path -LiteralPath $workerPidFile) {
        $savedWorker = Get-Process -Id ([int](Get-Content -LiteralPath $workerPidFile)) -ErrorAction SilentlyContinue
        if ($savedWorker -and $savedWorker.Path -eq $python) { $workerRunning = $true }
    }
    if (-not $workerRunning) {
        $worker = Start-Process -FilePath $python -ArgumentList '-X utf8 -m app.worker' -WorkingDirectory $apiDir -WindowStyle Hidden -PassThru -RedirectStandardOutput "$localDir\worker.log" -RedirectStandardError "$localDir\worker-error.log"
        $worker.Id | Set-Content -LiteralPath $workerPidFile
    }
}
if (-not (Test-Endpoint 'http://127.0.0.1:8001/health')) {
    $apiProc = Start-Process -FilePath $python -ArgumentList '-X utf8 -m uvicorn app.main:app --host 127.0.0.1 --port 8001' -WorkingDirectory $apiDir -WindowStyle Hidden -PassThru -RedirectStandardOutput "$localDir\api.log" -RedirectStandardError "$localDir\api-error.log"
    $apiProc.Id | Set-Content "$localDir\api.pid"
}
if (-not (Test-Endpoint 'http://127.0.0.1:8000')) {
    $nodeCommand = Get-Command 'node' -ErrorAction SilentlyContinue
    $node = if ($nodeCommand) { $nodeCommand.Source } else { 'C:\Program Files\nodejs\node.exe' }
    if (-not (Test-Path -LiteralPath $node)) { throw 'Không tìm thấy Node.js. Cài Node 20.19+ hoặc thêm node vào PATH.' }
    $webProc = Start-Process -FilePath $node -ArgumentList 'node_modules/vite/bin/vite.js --host 127.0.0.1 --port 8000 --strictPort' -WorkingDirectory $webDir -WindowStyle Hidden -PassThru -RedirectStandardOutput "$localDir\web.log" -RedirectStandardError "$localDir\web-error.log"
    $webProc.Id | Set-Content "$localDir\web.pid"
}
# /health/ready also requires Redis, so only demand it when Redis is up.
$apiProbe = if ($redisUp) { 'http://127.0.0.1:8001/health/ready' } else { 'http://127.0.0.1:8001/health' }
foreach ($url in @($apiProbe, 'http://127.0.0.1:8000')) {
    $ready = $false
    for ($attempt = 0; $attempt -lt 40; $attempt++) {
        if (Test-Endpoint $url) { $ready = $true; break }
        Start-Sleep -Milliseconds 500
    }
    if (-not $ready) { throw "Service not ready: $url. Inspect .local logs." }
}
if ($redisUp) {
    # This process calls the actual /transactions endpoint every 4.2 seconds.
    # Each item is therefore committed, queued, scored, and broadcast—not held in
    # browser memory like the HTML mock-up.
    $simulatorPidFile = Join-Path $localDir 'simulator.pid'
    $startSimulator = $true
    if (Test-Path -LiteralPath $simulatorPidFile) {
        $savedSimulator = Get-Process -Id ([int](Get-Content -LiteralPath $simulatorPidFile)) -ErrorAction SilentlyContinue
        if ($savedSimulator -and $savedSimulator.Path -eq $python) { $startSimulator = $false }
        else { Remove-Item -LiteralPath $simulatorPidFile -Force }
    }
    if ($startSimulator) {
        $simulator = Start-Process -FilePath $python -ArgumentList @('-X', 'utf8', '-m', 'database.simulator.live_stream', '--api-key-file', $demoKeyFile, '--delay', '4.2', '--scenario-every', '60') -WorkingDirectory $projectRoot -WindowStyle Hidden -PassThru -RedirectStandardOutput "$localDir\simulator.log" -RedirectStandardError "$localDir\simulator-error.log"
        $simulator.Id | Set-Content -LiteralPath $simulatorPidFile
    }
}
if ($OpenEditor) { & code.cmd --new-window $projectRoot }
Write-Output 'hệ thống giám sát giao dịch và phát hiện gian lận web console: http://127.0.0.1:8000'
Write-Output 'hệ thống giám sát giao dịch và phát hiện gian lận API docs: http://127.0.0.1:8001/docs'
if (Test-Path -LiteralPath $demoPasswordFile) { Write-Output 'Demo accounts created by the seed: password in .local\demo-password.txt' }
if ($redisUp) { Write-Output 'hệ thống giám sát giao dịch và phát hiện gian lận live simulator: enabled (PostgreSQL-backed)' }
else { Write-Output 'hệ thống giám sát giao dịch và phát hiện gian lận live simulator / worker / realtime: disabled (Redis not running)' }
Write-Output 'Stop everything with scripts\stop-local.ps1'
