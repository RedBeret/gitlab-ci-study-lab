[CmdletBinding()]
param()

$ErrorActionPreference = "Stop"
Set-StrictMode -Version Latest

$repoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path

Push-Location $repoRoot
try {
    if (-not (Get-Command docker -ErrorAction SilentlyContinue)) {
        throw "Docker Desktop with docker compose is required for the Windows-first path."
    }

    & docker compose down --remove-orphans
    if ($LASTEXITCODE -ne 0) {
        throw ("docker compose down failed with exit code {0}" -f $LASTEXITCODE)
    }
}
finally {
    Pop-Location
}
