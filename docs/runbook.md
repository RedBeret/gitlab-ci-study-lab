# Runbook

## Start

Windows-first path:

```powershell
pwsh -File .\scripts\Start-Demo.ps1
```

This builds the lab images if needed, resets the simulator to baseline, runs the CI-parity path, and leaves artifacts on disk.

Rollback notes:

- This workflow mutates simulator state because it includes reset and deploy.
- If you want to undo the deploy, run `docker compose run --rm controller make rollback`.
- If you only want the clean baseline, run `pwsh -File .\scripts\Reset-Lab.ps1`.

## Stop

```powershell
pwsh -File .\scripts\Stop-Lab.ps1
```

This stops and removes local containers. Artifact files remain on disk for review.

Rollback notes:

- Stop is not a config rollback. It only shuts down runtime services.
- If you restart the lab without resetting, SQLite state is still available under `.runtime/simulator`.

## Reset

```powershell
pwsh -File .\scripts\Reset-Lab.ps1
```

This restores the simulator to the synthetic baseline state.

Rollback notes:

- Reset is intentionally destructive to current synthetic state.
- Recovery after reset is to rerun render and deploy so the intended config becomes current again.

## Verify

```powershell
pwsh -File .\scripts\Invoke-CiLocal.ps1
```

Review these files after a run:

- `artifacts/rendered/edge-a1.cfg`
- `artifacts/backups/edge-a1-predeploy.json`
- `artifacts/deploy-summary/deploy-summary.json`
- `artifacts/deploy-summary/verify-summary.json`
- `artifacts/junit/integration.xml`

Rollback notes:

- Verify is read-mostly, but the integration test resets and redeploys the synthetic simulator to prove determinism.
- If you need to restore the pre-test state, rerun deploy or use rollback after the deploy step.

## Rollback

```powershell
docker compose run --rm controller make rollback
```

Or use the GitLab `rollback_simulator` manual job.

Rollback notes:

- Rollback changes state by restoring the latest backup or baseline.
- If the latest backup is already the current state, the workflow returns a no-op summary.
- If rollback returns you to baseline and you want the rendered state back, rerun `make render` and `make deploy`.

