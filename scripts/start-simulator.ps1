param(
    # Khoá ingestion thô; bỏ trống để dùng .local\live-demo-api-key.txt do start-local.ps1 tạo.
    [string]$ApiKey,
    [double]$DelaySeconds = 4.2,
    # Chèn một kịch bản gian lận/AML ngẫu nhiên sau mỗi N giao dịch thường (0 = tắt).
    [int]$ScenarioEvery = 60,
    # Phát ngay một kịch bản cụ thể, vd. s04_funnel, s09_velocity (xem database/README.md).
    [string]$Scenario
)

$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path -Parent $PSScriptRoot
$python = Join-Path $projectRoot '.venv\Scripts\python.exe'
if (-not (Test-Path $python)) { throw 'Không tìm thấy .venv. Hãy chạy scripts\setup_windows.ps1 trước.' }

$cliArgs = @('-X', 'utf8', '-m', 'database.simulator.live_stream', '--delay', $DelaySeconds, '--scenario-every', $ScenarioEvery)
if ($ApiKey) { $cliArgs += @('--api-key', $ApiKey) }
if ($Scenario) { $cliArgs += @('--scenario', $Scenario) }

Push-Location $projectRoot
try { & $python @cliArgs } finally { Pop-Location }
