# gitlab-pipeline-study-lab

![Windows Host](https://img.shields.io/badge/host-Windows%2011-0078D4)
![Tooling](https://img.shields.io/badge/tooling-Docker%20or%20WSL2-2496ED)
![Python](https://img.shields.io/badge/python-3.12-3776AB)
![Synthetic Only](https://img.shields.io/badge/data-synthetic%20only-2EA043)
![License: MIT](https://img.shields.io/badge/license-MIT-2EA043)

A Windows-first, local-only GitLab CI/CD training lab that teaches the full loop without touching real infrastructure.

I built this repo to make GitLab CI/CD easier to learn from a Windows host. Most examples either assume Linux everywhere or quietly lean on real infrastructure. This project does neither. It keeps the host experience native to PowerShell, pushes Linux-only tooling into Docker or WSL2, and uses a synthetic simulator so the workflow stays safe, repeatable, and fast.

Maintained in the style of a practical `RedBeret` dev repo: clear docs, safe defaults, and a setup that respects the Windows host instead of fighting it.

## What this teaches

- How `.gitlab-ci.yml` stages map cleanly to validate, render, deploy, verify, and rollback.
- How to keep local execution and CI behavior aligned.
- How artifacts prove what changed, what was rendered, and what was verified.
- How to use manual deployment gates on `main`.
- How safer automation looks in practice with validation, timeouts, retries, health checks, structured logging, and idempotent operations.
- How to study Ansible-driven convergence without pretending Windows should be the native control node.

## What this is not

- It is not a production deployment framework.
- It is not a real network emulator.
- It is not a lab that uses customer data, real credentials, or proprietary images.
- It is not a recommendation to run Ansible natively on Windows for production work.

## Why this repo is safe

- Hostnames are fake. Example: `edge-a1`
- IPs stay inside RFC5737 ranges. Examples: `192.0.2.0/24`, `198.51.100.0/24`, `203.0.113.0/24`
- Serials and usernames are fake. Examples: `LABSN0001`, `ops.engineer`, `lab.bootstrap`
- Secrets stay local in `.env` and are never committed
- The simulator is disposable and easy to reset

## Quick start

Requirements:

- Windows 10 or 11
- [PowerShell 7](https://learn.microsoft.com/powershell/)
- Docker Desktop with Compose enabled
- Optional: WSL2 Ubuntu if you want to run `make` directly

Start the full demo from Windows PowerShell:

```powershell
pwsh -File .\scripts\Start-Demo.ps1
```

The steady-state demo path is designed to finish in under five minutes after the initial image build.

Run the CI-parity path without the demo reset:

```powershell
pwsh -File .\scripts\Invoke-CiLocal.ps1
```

Reset the synthetic lab:

```powershell
pwsh -File .\scripts\Reset-Lab.ps1
```

Stop the containers:

```powershell
pwsh -File .\scripts\Stop-Lab.ps1
```

## What happens during the demo

1. The simulator is reset to a known synthetic baseline.
2. The intent file is validated.
3. The intended device config is rendered into an artifact.
4. The simulator health check runs.
5. Ansible deploys the rendered config to the simulator.
6. Verification checks confirm the simulator state matches intent.
7. Artifacts are packaged so you can inspect the evidence.

## Architecture

```mermaid
flowchart LR
  WinPS["Windows PowerShell"] --> Compose["docker compose"]
  Compose --> Controller["controller container<br/>Make + Ansible + pytest"]
  Compose --> Simulator["cli-device-sim<br/>Python HTTP simulator + SQLite"]
  Controller --> Artifacts["artifacts/<br/>rendered, backups, junit, summaries"]
  Controller --> GitLab[".gitlab-ci.yml<br/>same stage order as local run"]
```

## Pipeline overview

| Stage | Purpose | Key outputs |
| --- | --- | --- |
| `validate` | Lint YAML, lint Python, validate synthetic intent | `validate-summary.json` |
| `render` | Turn intent into the intended config | `artifacts/rendered/edge-a1.cfg` |
| `deploy` | Health check and converge state with Ansible | backup JSON, deploy summary |
| `verify` | Prove the deployed state matches intent | JUnit XML, verify summary, packaged artifacts |
| `rollback` | Restore the latest backup or baseline | rollback summary |

The deploy stage is manual on `main`. On non-`main` branches it runs automatically so the full learning loop is easier to practice.

## Project layout

```text
.
|-- .gitlab-ci.yml
|-- Makefile
|-- docker-compose.yml
|-- ansible/
|-- data/
|-- docs/
|-- scripts/
|-- src/gitlab_pipeline_study_lab/
`-- tests/
```

## Commands worth knowing

| Command | What it does |
| --- | --- |
| `pwsh -File .\scripts\Start-Demo.ps1` | Runs the under-5-minute demo path from Windows |
| `pwsh -File .\scripts\Invoke-CiLocal.ps1` | Runs the same logical flow as CI from Windows |
| `docker compose run --rm controller make validate` | Runs validation inside the Linux controller |
| `docker compose run --rm controller make deploy` | Deploys the rendered config to the simulator |
| `docker compose run --rm controller make verify` | Runs integration checks and verification |
| `docker compose run --rm controller make rollback` | Rolls back the latest deploy |

## Artifacts to inspect

- `artifacts/rendered/edge-a1.cfg`
- `artifacts/backups/edge-a1-predeploy.json`
- `artifacts/deploy-summary/render-summary.json`
- `artifacts/deploy-summary/deploy-summary.json`
- `artifacts/deploy-summary/verify-summary.json`
- `artifacts/junit/integration.xml`
- `artifacts/package/gitlab-pipeline-study-lab-artifacts.zip`

## Rollback notes for mutating workflows

| Workflow | What changes | How to undo it |
| --- | --- | --- |
| `scripts/Start-Demo.ps1` | Resets and redeploys simulator state | Run `pwsh -File .\scripts\Reset-Lab.ps1` for baseline, or run rollback after deploy |
| `scripts/Invoke-CiLocal.ps1` | Deploys rendered config to the simulator | Run `docker compose run --rm controller make rollback` |
| `scripts/Reset-Lab.ps1` | Replaces current simulator state with baseline | Rerun render and deploy if you want the intended state back |
| `make deploy` / `deploy_to_simulator` | Mutates SQLite-backed simulator state | Use the latest backup through the rollback playbook |
| `make rollback` / `rollback_simulator` | Restores latest backup or baseline | Rerun deploy if you want the newer rendered state back |

## WSL and Docker notes

- Docker is the primary path for Windows users.
- The `Makefile` is included for WSL2 Ubuntu and Linux-based CI runners.
- WSL is treated here as a study controller, not as a production controller pattern.

## Optional runner study path

If you want to extend the lab with a local Windows GitLab Runner:

- Use a Windows shell runner for PowerShell-oriented study tasks.
- Keep Linux-only jobs in Docker or on a Linux runner.
- Compare the local PowerShell flow with GitLab job logs to see where parity holds and where runner behavior differs.

## Study path

1. Run `pwsh -File .\scripts\Start-Demo.ps1`
2. Read [docs/study-guide.md](docs/study-guide.md)
3. Review [docs/engineering-notes.md](docs/engineering-notes.md)
4. Walk the recovery steps in [docs/runbook.md](docs/runbook.md)
5. Use [docs/review-questions.md](docs/review-questions.md) to quiz yourself

## Docs

- [Engineering notes](docs/engineering-notes.md)
- [Study guide](docs/study-guide.md)
- [Runbook](docs/runbook.md)
- [Failure modes](docs/failure-modes.md)
- [Review questions](docs/review-questions.md)
- [Architectural decisions](docs/adr)

## Community

- [Contributing guide](CONTRIBUTING.md)
- [Code of conduct](CODE_OF_CONDUCT.md)
- [Security policy](SECURITY.md)
- [Changelog](CHANGELOG.md)

## Contributing

If you want to improve the lab, open an issue or a pull request. Keep it Windows-first, synthetic-only, and local-safe. More detail lives in [CONTRIBUTING.md](CONTRIBUTING.md).

## License

This project is released under the [MIT License](LICENSE).
# gitlab-ci-study-lab
# gitlab-ci-study-lab
# gitlab-ci-study-lab
