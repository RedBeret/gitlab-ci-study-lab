# Contributing

Thanks for taking the time to improve this repo.

## Contribution rules

- Keep the lab Windows-first from the user point of view.
- Keep Linux-only tooling in Docker or WSL2.
- Keep all data synthetic. No real hostnames, real IP plans, real credentials, or copied production configs.
- Preserve the local-only safety model.
- Prefer readable teaching value over clever implementation.

## Local workflow

1. Start Docker Desktop.
2. Run `pwsh -File .\scripts\Invoke-CiLocal.ps1`.
3. Inspect the artifacts generated under `artifacts/`.
4. Update docs when behavior changes.

## Pull request checklist

- Did you keep the Windows PowerShell path working?
- Did you avoid introducing real data or secrets?
- Did you update rollback notes for any mutating workflow?
- Did you keep the README accurate?
- Did you preserve local and CI parity?

