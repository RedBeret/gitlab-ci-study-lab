# Engineering Notes

## Problem statement

Build a safe repo that teaches GitLab CI/CD end to end without real infrastructure. The lab should validate an intent file, render config, deploy to a synthetic simulator through Ansible, verify the result, and support a Windows PowerShell path that mirrors CI behavior.

## Constraints

- Windows is the host platform.
- Linux-only tooling runs in Docker or WSL2 Ubuntu.
- No real devices, customer data, credentials, or proprietary images.
- Demo path should complete in under five minutes after image build.
- GitLab pipeline should stay readable and minimal.

## Assumptions

- Docker Desktop is available on the Windows host.
- GitLab CI runners can install Python dependencies at job start.
- The simulator can be stateful across local runs via SQLite and across CI jobs via artifacts.
- A single synthetic target is enough to teach the loop without adding noisy inventory complexity.

## Design choices

- Python 3.12 drives validation, rendering, health checks, packaging, and the simulator.
- Typer provides a small CLI surface for local and CI parity.
- Pydantic validates synthetic-only intent and blocks non-RFC5737 addressing.
- SQLite stores simulator state and backups because it is simple, local, and inspectable.
- Ansible runs the deploy and rollback steps so learners can see where convergence logic fits.
- Docker Compose provides a clean Windows-first runtime boundary.

## Trade-offs

- A custom lightweight simulator is easier to inspect than a full network emulator, but it teaches less about device-specific behavior.
- Starting a local simulator process inside CI jobs is more portable than full Docker-in-Docker, but it is less production-like.
- One target host keeps the repo approachable, but it does not model multi-device orchestration.
- PowerShell wrappers prioritize approachability for Windows users over absolute flexibility.

## Known limitations

- The simulator models config state, not vendor command semantics.
- The GitLab runner documentation is instructional, not automated.
- Background simulator startup in CI is intentionally simple and not hardened for high parallelism.
- WSL is treated as a study path only, not a recommended production controller pattern.

## Stage rationale

- `validate`: stop obvious mistakes early with YAML lint, Python lint, and explicit intent validation.
- `render`: generate the intended config as an artifact so later jobs act on the same input.
- `deploy`: prove the simulator is healthy, then converge the rendered state with Ansible.
- `verify`: assert the deployed state matches the rendered state and package proof artifacts.
- `rollback`: keep a manual escape hatch that restores the latest backup or baseline.

## Data flow

```mermaid
sequenceDiagram
  participant User as Windows PowerShell
  participant Controller as Docker controller
  participant Simulator as cli-device-sim
  participant Artifacts as artifacts/

  User->>Controller: make ci-local
  Controller->>Controller: validate intent and lint
  Controller->>Artifacts: write rendered config
  Controller->>Simulator: health check
  Controller->>Simulator: Ansible deploy
  Simulator-->>Controller: changed/no-op + backup id
  Controller->>Artifacts: write backup + deploy summary
  Controller->>Simulator: verify current state
  Controller->>Artifacts: write junit + verify summary + zip
```

## Structured logging notes

- Python CLI and simulator emit JSON logs.
- Health checks, resets, renders, and verification all produce machine-readable summaries.
- Ansible writes human-readable task output and JSON summary artifacts.

## Rollback notes for mutating workflows

- Deploy writes a backup before changing synthetic state. Roll back with `ansible/playbooks/rollback.yml`.
- Reset discards current simulator state and restores baseline. Recovery is to redeploy the intended state.
- Rollback itself is mutating. If you need the newer config again, rerun `render` and `deploy`.

