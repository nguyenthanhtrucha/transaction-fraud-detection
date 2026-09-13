param(
    [ValidateSet('Docker', 'Native')]
    [string]$Mode = 'Docker'
)

$ErrorActionPreference = 'Stop'
$failures = [System.Collections.Generic.List[string]]::new()

function Convert-Version([string]$Text) {
    $match = [regex]::Match($Text, '(\d+)\.(\d+)(?:\.(\d+))?')
    if (-not $match.Success) { return $null }
    $patch = if ($match.Groups[3].Success) { $match.Groups[3].Value } else { '0' }
    return [version]::new($match.Groups[1].Value, $match.Groups[2].Value, $patch)
}

function Require-Command([string]$Name, [string]$Hint) {
    $command = Get-Command $Name -ErrorAction SilentlyContinue
    if (-not $command) {
        $script:failures.Add("Missing $Name. $Hint")
        return $null
    }
    return $command.Source
}

$git = Require-Command 'git' 'Install Git 2.40 or newer.'
if ($git) {
    $gitText = & $git --version
    Write-Output "Git: $gitText"
    if ((Convert-Version $gitText) -lt [version]'2.40.0') { $failures.Add('Git 2.40 or newer is required.') }
}

if ($Mode -eq 'Docker') {
    $docker = Require-Command 'docker' 'Install and start Docker Desktop/Engine.'
    if ($docker) {
        $oldErrorPreference = $ErrorActionPreference
        $ErrorActionPreference = 'SilentlyContinue'
        $dockerText = & $docker version --format 'Docker client {{.Client.Version}}' 2>$null
        $dockerStatus = $LASTEXITCODE
        $composeText = & $docker compose version 2>$null
        $composeStatus = $LASTEXITCODE
        $ErrorActionPreference = $oldErrorPreference
        if ($dockerStatus -ne 0) { $failures.Add('Docker daemon is not ready.') }
        else { Write-Output $dockerText }
        if ($composeStatus -ne 0) { $failures.Add('Docker Compose v2 is not available.') }
        else { Write-Output $composeText }
    }
} else {
    $pyLauncher = Get-Command 'py' -ErrorAction SilentlyContinue
    $pythonCommand = Get-Command 'python' -ErrorAction SilentlyContinue
    $venvPython = Join-Path (Split-Path -Parent $PSScriptRoot) '.venv\Scripts\python.exe'
    try {
        if (Test-Path -LiteralPath $venvPython) { $pythonVersion = & $venvPython --version }
        elseif ($pyLauncher) { $pythonVersion = & $pyLauncher.Source -3.12 --version }
        elseif ($pythonCommand) { $pythonVersion = & $pythonCommand.Source --version }
        else { $pythonVersion = $null }
    } catch { $pythonVersion = $null }
    if (-not $pythonVersion) { $failures.Add('Python 3.12 x64 is not available.') }
    elseif ((Convert-Version $pythonVersion).Major -ne 3 -or (Convert-Version $pythonVersion).Minor -ne 12) {
        $failures.Add('Native profile requires Python 3.12.x.')
    } else {
        Write-Output "Python: $pythonVersion"
    }
    $node = Require-Command 'node' 'Install Node.js 20.19 or newer (Node 22 LTS recommended).'
    if ($node) {
        $nodeText = & $node --version
        Write-Output "Node: $nodeText"
        if ((Convert-Version $nodeText) -lt [version]'20.19.0') { $failures.Add('Node.js 20.19.0 or newer is required.') }
    }
    $npm = Require-Command 'npm' 'npm is normally installed with Node.js.'
    if ($npm) {
        $npmText = & $npm --version
        Write-Output "npm: $npmText"
        if ((Convert-Version $npmText) -lt [version]'10.0.0') { $failures.Add('npm 10 or newer is required.') }
    }
    $pg = Get-Command 'pg_isready' -ErrorAction SilentlyContinue
    if (-not $pg) {
        $pg = Get-ChildItem 'C:\Program Files\PostgreSQL\*\bin\pg_isready.exe' -ErrorAction SilentlyContinue |
            Sort-Object { [int]$_.Directory.Parent.Name } -Descending | Select-Object -First 1
    }
    if ($pg) {
        $pgPath = if ($pg.Source) { $pg.Source } else { $pg.FullName }
        $pgText = & $pgPath --version
        Write-Output "PostgreSQL client: $pgText ($pgPath)"
        if ((Convert-Version $pgText) -lt [version]'16.0.0') { $failures.Add('PostgreSQL 16 or newer is required.') }
    }
    else { $failures.Add('PostgreSQL 16+ is missing or pg_isready is not in PATH.') }
    $redisReady = Test-NetConnection -ComputerName 127.0.0.1 -Port 56379 -InformationLevel Quiet -WarningAction SilentlyContinue
    $docker = Get-Command 'docker' -ErrorAction SilentlyContinue
    $dockerReady = $false
    if (-not $redisReady -and $docker) {
        $oldErrorPreference = $ErrorActionPreference
        $ErrorActionPreference = 'SilentlyContinue'
        & $docker.Source info --format '{{.ServerVersion}}' 2>$null | Out-Null
        $dockerReady = $LASTEXITCODE -eq 0
        $ErrorActionPreference = $oldErrorPreference
    }
    if (-not $redisReady -and -not $dockerReady) {
        $failures.Add('Realtime requires a Redis-compatible server on 127.0.0.1:56379 or a ready Docker daemon.')
    }
    Write-Output "Redis source: $(if ($redisReady) { '127.0.0.1:56379' } elseif ($dockerReady) { 'Docker' } else { 'not ready' })"
}

if ($failures.Count -gt 0) {
    $failures | ForEach-Object { Write-Error $_ }
    exit 1
}

Write-Output "Prerequisites for ${Mode}: OK"
