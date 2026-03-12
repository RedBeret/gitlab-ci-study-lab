[CmdletBinding()]
param(
    [switch]$NoBuild,
    [switch]$StopWhenDone
)

$ErrorActionPreference = "Stop"
Set-StrictMode -Version Latest

function Invoke-External {
    param(
        [Parameter(Mandatory = $true)]
        [string[]]$Command
    )

    $commandName = $Command[0]
    $commandArgs = @()
    if ($Command.Length -gt 1) {
        $commandArgs = $Command[1..($Command.Length - 1)]
    }

    & $commandName @commandArgs
    if ($LASTEXITCODE -ne 0) {
        throw ("Command failed with exit code {0}: {1}" -f $LASTEXITCODE, ($Command -join " "))
    }
}

$repoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path

Push-Location $repoRoot
try {
    if (-not (Get-Command docker -ErrorAction SilentlyContinue)) {
        throw "Docker Desktop with docker compose is required for the Windows-first path."
    }

    if (-not $NoBuild) {
        Invoke-External -Command @("docker", "compose", "build", "controller", "cli-device-sim")
    }

    Invoke-External -Command @("docker", "compose", "up", "-d", "cli-device-sim")
    Invoke-External -Command @("docker", "compose", "run", "--rm", "controller", "make", "ci-local")
}
finally {
    if ($StopWhenDone -and (Get-Command docker -ErrorAction SilentlyContinue)) {
        Invoke-External -Command @("docker", "compose", "down")
    }
    Pop-Location
}
