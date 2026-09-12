$ErrorActionPreference = 'Stop'

$root = Split-Path -Parent $PSScriptRoot
$venvDir = Join-Path $root '.venv'
$python = Join-Path $venvDir 'Scripts\python.exe'
$requirements = Join-Path $root 'apps\api\requirements-dev.txt'
$envFile = Join-Path $root 'apps\api\.env'
$envExample = Join-Path $root 'apps\api\.env.example'

Write-Host '== hệ thống giám sát giao dịch và phát hiện gian lận setup ==' -ForegroundColor Cyan

if (-not (Test-Path $python)) {
    $launcher = Get-Command py -ErrorAction SilentlyContinue
    if ($launcher) {
        & $launcher.Source -3.12 -m venv $venvDir
    } else {
        $systemPython = Get-Command python -ErrorAction Stop
        & $systemPython.Source -m venv $venvDir
    }
}

if (-not (Test-Path $python)) {
    throw "Cannot create .venv at $venvDir"
}

Write-Host 'Cài Python dependencies...'
& $python -m pip install -r $requirements
if ($LASTEXITCODE -ne 0) { throw 'Python dependency installation failed.' }
& $python -m pip check
if ($LASTEXITCODE -ne 0) { throw 'Python dependency check failed.' }

if (-not (Test-Path $envFile)) {
    # A fresh random JWT signing key per machine; secrets are never committed.
    $bytes = New-Object byte[] 32
    [System.Security.Cryptography.RandomNumberGenerator]::Create().GetBytes($bytes)
    $jwt = -join ($bytes | ForEach-Object { $_.ToString('x2') })
    $content = (Get-Content -LiteralPath $envExample -Raw) -replace '(?m)^JWT_SECRET_KEY=.*$', "JWT_SECRET_KEY=$jwt"
    # UTF-8 without BOM: a BOM would hide the first variable from pydantic-settings.
    [System.IO.File]::WriteAllText($envFile, $content, (New-Object System.Text.UTF8Encoding $false))
    Write-Host 'Created apps\api\.env from apps\api\.env.example with a random JWT_SECRET_KEY.' -ForegroundColor Green
    Write-Host 'Set the PostgreSQL password in DATABASE_URL (apps\api\.env).' -ForegroundColor Yellow
} else {
    Write-Host 'apps\api\.env already exists; keeping current configuration.' -ForegroundColor Green
}

Write-Host 'Setup complete.' -ForegroundColor Green
Write-Host "Python: $python"
