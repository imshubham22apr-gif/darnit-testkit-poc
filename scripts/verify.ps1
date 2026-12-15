$ErrorActionPreference = "Stop"
$PocRoot = Split-Path -Parent $PSScriptRoot
$DarnitRef = "C:\Users\dhara\Documents\Aashish\darnit-ref"

Write-Host "==> Running darnit-testkit-poc verification..."
New-Item -ItemType Directory -Force -Path "$PocRoot\out" | Out-Null

$VenvPython = "$DarnitRef\.venv\Scripts\python.exe"
uv pip install --python $VenvPython --no-deps -e "$PocRoot\darnit-testkit" -e "$PocRoot\examples\independent-plugin" | Out-Null

& $VenvPython -m pytest "$PocRoot\tests\test_testkit.py" -v | Tee-Object -FilePath "$PocRoot\out\verify-output.txt"
exit $LASTEXITCODE
