param(
    [string]$OutputDirectory = 'testBaoCao'
)

$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path -Parent $PSScriptRoot
$outputRoot = if ([System.IO.Path]::IsPathRooted($OutputDirectory)) {
    [System.IO.Path]::GetFullPath($OutputDirectory)
} else {
    [System.IO.Path]::GetFullPath((Join-Path $projectRoot $OutputDirectory))
}

$projectRootFull = [System.IO.Path]::GetFullPath($projectRoot).TrimEnd('\')
if (-not $outputRoot.StartsWith($projectRootFull + '\', [System.StringComparison]::OrdinalIgnoreCase)) {
    throw 'OutputDirectory must be inside the project directory.'
}

New-Item -ItemType Directory -Force -Path $outputRoot | Out-Null
$stageRoot = Join-Path $outputRoot ('.staging-' + [guid]::NewGuid().ToString('N'))
$bundleRoot = Join-Path $stageRoot 'transaction-fraud-detection'
$zipPath = Join-Path $outputRoot 'transaction-fraud-detection-test.zip'
$guidePath = Join-Path $outputRoot 'HUONG_DAN_TEST_MAY_KHAC.md'

$sourceDirectories = @('.github', 'apps', 'database', 'docs', 'scripts', 'tests', 'tooling')
$sourceFiles = @(
    '.dockerignore',
    '.env.example',
    '.gitignore',
    'docker-compose.yml',
    'pytest.ini',
    'README.md'
)
$excludedDirectories = @(
    '.git', '.local', '.venv', '.pytest_cache', '.npm-cache',
    'node_modules', 'dist', 'tmp', 'word_baoCao', '__pycache__',
    'testBaoCao'
)

function Test-PackageFile([System.IO.FileInfo]$File) {
    $relative = $File.FullName.Substring($projectRootFull.Length).TrimStart('\')
    $segments = $relative -split '[\\/]'
    for ($i = 0; $i -lt ($segments.Length - 1); $i++) {
        if ($excludedDirectories -contains $segments[$i]) { return $false }
    }
    if ($File.Name -eq '.env') { return $false }
    if ($File.Name -eq '.coverage') { return $false }
    if ($File.Name -like '~$*') { return $false }
    if ($File.Extension -in @('.pyc', '.pyo', '.log', '.pid')) { return $false }
    return $true
}

function Copy-PackageFile([System.IO.FileInfo]$File) {
    $relative = $File.FullName.Substring($projectRootFull.Length).TrimStart('\')
    $destination = Join-Path $bundleRoot $relative
    New-Item -ItemType Directory -Force -Path (Split-Path -Parent $destination) | Out-Null
    Copy-Item -LiteralPath $File.FullName -Destination $destination
}

try {
    New-Item -ItemType Directory -Force -Path $bundleRoot | Out-Null

    foreach ($relativeDirectory in $sourceDirectories) {
        $sourceDirectory = Join-Path $projectRoot $relativeDirectory
        if (-not (Test-Path -LiteralPath $sourceDirectory)) { continue }
        Get-ChildItem -LiteralPath $sourceDirectory -Recurse -File -Force |
            Where-Object { Test-PackageFile $_ } |
            ForEach-Object { Copy-PackageFile $_ }
    }

    foreach ($relativeFile in $sourceFiles) {
        $sourceFile = Get-Item -LiteralPath (Join-Path $projectRoot $relativeFile)
        Copy-PackageFile $sourceFile
    }

    if (Test-Path -LiteralPath $guidePath) {
        Copy-Item -LiteralPath $guidePath -Destination (Join-Path $bundleRoot 'HUONG_DAN_TEST_MAY_KHAC.md')
    }

    if (Test-Path -LiteralPath $zipPath) {
        Remove-Item -LiteralPath $zipPath -Force
    }
    Compress-Archive -LiteralPath $bundleRoot -DestinationPath $zipPath -CompressionLevel Optimal
    Write-Output $zipPath
} finally {
    if (Test-Path -LiteralPath $stageRoot) {
        Remove-Item -LiteralPath $stageRoot -Recurse -Force
    }
}
