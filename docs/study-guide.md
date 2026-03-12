# Study Guide

## Concepts covered

- GitLab stages and jobs
- Manual deployment gates
- Artifact flow between jobs
- Local and CI parity
- Windows host boundaries
- Docker-based Linux tooling
- Idempotent deploy behavior
- Health checks and failure isolation

## Key commands

```powershell
pwsh -File .\scripts\Start-Demo.ps1
pwsh -File .\scripts\Invoke-CiLocal.ps1
pwsh -File .\scripts\Reset-Lab.ps1
pwsh -File .\scripts\Stop-Lab.ps1
```

```bash
make validate
make render
make health-check
make deploy
make verify
make rollback
make package-artifacts
```

## Diagram

```mermaid
flowchart TD
  A["Intent YAML"] --> B["validate"]
  B --> C["render"]
  C --> D["deploy"]
  D --> E["verify"]
  D --> F["rollback"]
  C --> G["rendered artifact"]
  D --> H["backup + deploy summary"]
  E --> I["junit + package zip"]
```

## Glossary

- Artifact: a file saved by a job so later jobs or reviewers can inspect it.
- Convergence: moving the current state toward the intended state.
- Idempotent: safe to run again without creating extra changes when state already matches.
- Local parity: using the same logical steps locally and in CI.
- Manual gate: a job that waits for explicit approval before running.
- Simulator: the synthetic local target that stands in for a real device.

## How to read the pipeline

1. Start with `.gitlab-ci.yml` and note the stage order.
2. Map each job to a local `make` target or PowerShell script.
3. Look at `artifacts/` to see what each stage proves.
4. Compare deploy and rollback playbooks to understand the mutating steps.
5. Run the integration test to see why idempotence matters.

## Windows runner notes

- A Windows shell runner is useful for learning host behavior and PowerShell logging.
- Keep Ansible and Linux-only tooling in Docker or a Linux runner.
- If you wire this repo to GitLab.com, use tags to route Linux-only jobs away from a Windows shell runner.

## Common interview or review questions

- Why keep rendered config as an artifact instead of regenerating it later?
- Why use a manual gate only on `main`?
- Why is rollback manual instead of automatic?
- What proof files would you inspect after a failed deploy?
- Why is a synthetic simulator better than real infra for first-pass learning?

