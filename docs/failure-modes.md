# Failure Modes

| Symptom | Likely cause | How to prove it | How to recover |
| --- | --- | --- | --- |
| `health-check` fails | Simulator container is not running or port `8080` is blocked | Run `docker compose ps` and inspect `artifacts/deploy-summary/simulator.log` | Start the simulator with `docker compose up -d cli-device-sim` and rerun the health check |
| `validate-intent` fails | Intent file uses a non-synthetic hostname, IP, serial, or owner | Read the Pydantic validation error in the job output | Replace values with synthetic examples inside RFC5737 ranges |
| Ansible syntax check fails | Playbook or inventory YAML is malformed | Run `ansible-playbook --syntax-check -i ansible/inventory.yml ansible/playbooks/deploy.yml` | Fix YAML structure or variable references |
| Deploy summary shows `changed: false` unexpectedly | Simulator already matches the rendered config | Compare `artifacts/rendered/edge-a1.cfg` hash with the current simulator hash | Reset the simulator if you want to observe a fresh change |
| Integration test fails after deploy | Rendered config path is wrong or simulator state does not match expected output | Open `artifacts/deploy-summary/verify-summary.json` and the junit XML | Rerun `make render`, then `make deploy`, then `make verify` |
| Rollback says no backup is available | Simulator was reset or no prior deploy created a backup | Inspect `artifacts/backups/` and the rollback summary | Treat baseline as the safe restore point, then redeploy if needed |
| `docker compose build` fails on Windows | Docker Desktop is unavailable or blocked by local policy | Run `docker --version` and `docker compose version` | Start Docker Desktop or switch to a prepared WSL environment |
| GitLab deploy waits forever on `main` | Manual gate is working as designed | Open the pipeline UI and inspect the `deploy_to_simulator` job status | Approve the job manually or use a non-`main` branch for practice runs |

