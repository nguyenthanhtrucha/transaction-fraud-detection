$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
Push-Location $root
try {
    # Include untracked, non-ignored files so the check also protects changes before `git add`.
    $tracked = @(git ls-files --cached --others --exclude-standard)
    if ($LASTEXITCODE -ne 0) { throw 'Cannot read the Git candidate file list.' }

    $forbidden = $tracked | Where-Object {
        (($_ -match '(^|/)(\.env|\.local|\.venv|node_modules|dist|tmp)(/|$)') -and
         ($_ -notmatch '(^|/)\.env\.example$')) -or
        ($_ -match '(?i)\.(pem|key|p12|pfx|dump|backup)$')
    }
    if ($forbidden) {
        $forbidden | ForEach-Object { Write-Error "Tracked runtime/secret file: $_" }
        exit 1
    }

    $patterns = @(
        'AKIA[0-9A-Z]{16}',
        '(^|[^A-Za-z])sk-[A-Za-z0-9_-]{20,}',
        'gh[pousr]_[A-Za-z0-9_]{20,}',
        '-----BEGIN (RSA |EC |OPENSSH )?PRIVATE KEY-----'
    )
    $hits = [System.Collections.Generic.List[string]]::new()
    foreach ($file in $tracked) {
        if (-not (Test-Path -LiteralPath $file -PathType Leaf)) { continue }
        foreach ($pattern in $patterns) {
            foreach ($match in (Select-String -LiteralPath $file -Pattern $pattern -AllMatches -ErrorAction SilentlyContinue)) {
                $hits.Add("$file`:$($match.LineNumber)")
            }
        }
    }
    if ($hits.Count -gt 0) {
        $hits | Sort-Object -Unique | ForEach-Object { Write-Error "Possible secret at $_ (content redacted)" }
        exit 1
    }

    Write-Output 'Repository hygiene: PASS (no forbidden tracked file or high-confidence secret pattern).'
} finally {
    Pop-Location
}
