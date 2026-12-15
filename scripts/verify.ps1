param(
    [string]$DarnitRef = ""
)

$ErrorActionPreference = "Stop"
$PocRoot = Split-Path -Parent $PSScriptRoot
$PinnedCommit = "322628525840b6b1940f1aaf731812ff1e459493"

if (-not $DarnitRef) {
    $SiblingRef = Join-Path (Split-Path -Parent $PocRoot) "darnit-ref"
    if (Test-Path $SiblingRef) {
        $DarnitRef = $SiblingRef
    } else {
        $DarnitRef = Join-Path $PocRoot ".cache\darnit-ref"
        if (-not (Test-Path $DarnitRef)) {
            Write-Host "==> Cloning pinned darnit ($PinnedCommit) into $DarnitRef..."
            New-Item -ItemType Directory -Force -Path (Split-Path -Parent $DarnitRef) | Out-Null
            git clone --depth 1 https://github.com/darnitdevorg/darnit.git $DarnitRef
            Push-Location $DarnitRef
            try {
                git fetch --depth 1 origin $PinnedCommit
                git checkout $PinnedCommit
            } finally {
                Pop-Location
            }
        }
    }
}

Write-Host "==> Verifying Darnit checkout at $DarnitRef..."
$ActualHead = (& git -C $DarnitRef rev-parse HEAD).Trim()
if ($ActualHead -ne $PinnedCommit) {
    Write-Error "Darnit checkout mismatch at '$DarnitRef': expected $PinnedCommit, got $ActualHead"
    exit 1
}

Write-Host "==> Running darnit-testkit-poc verification against $DarnitRef..."
New-Item -ItemType Directory -Force -Path "$PocRoot\out" | Out-Null

$VenvPython = "$DarnitRef\.venv\Scripts\python.exe"
if (-not (Test-Path $VenvPython)) {
    Push-Location $DarnitRef
    try {
        uv sync --no-dev | Out-Null
    } finally {
        Pop-Location
    }
}

uv pip install --python $VenvPython --no-deps -e "$PocRoot\darnit-testkit" -e "$PocRoot\examples\independent-plugin" | Out-Null

& $VenvPython -m pytest "$PocRoot\tests\test_testkit.py" -v | Tee-Object -FilePath "$PocRoot\out\verify-output.txt"
exit $LASTEXITCODE
