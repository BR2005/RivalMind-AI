$ErrorActionPreference = "Stop"
Push-Location (Join-Path $PSScriptRoot "..")
try {
    & ".\.venv\Scripts\python.exe" -m scripts.start
} finally {
    Pop-Location
}
