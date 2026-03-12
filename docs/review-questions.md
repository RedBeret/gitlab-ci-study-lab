# Review Questions

1. What problem does the render stage solve?
   It freezes the intended config into an artifact so deploy and verify use the same input.

2. Why is the deploy job manual on `main`?
   It teaches controlled promotion while still allowing faster practice on feature branches.

3. Why keep the simulator local-only?
   It removes risk, cost, and the temptation to use real data or infrastructure.

4. What makes the deploy workflow idempotent?
   The simulator compares config hashes and returns a no-op when state already matches.

5. Why is SQLite a reasonable choice here?
   It is local, easy to inspect, easy to reset, and sufficient for a single-node study lab.

6. What proves that deployment changed something?
   The deploy summary, the predeploy backup, and the post-deploy verification summary.

7. Why store backups before deploy?
   Rollback needs a known-good snapshot to restore.

8. What happens if reset is run by mistake?
   Current synthetic state is replaced by baseline, and recovery is to redeploy intended state.

9. Why keep Ansible in the loop if the simulator is simple?
   The point is to study convergence logic and CI orchestration, not just a Python API call.

10. Why use PowerShell as the primary entrypoint?
    The host is Windows, so the first-run experience should feel native to Windows users.

11. What artifacts would you inspect first after a failed verify step?
    The rendered config, deploy summary, verify summary, junit XML, and simulator log.

12. Why are RFC5737 ranges enforced?
    They prevent accidental drift into real addressing and reinforce the synthetic-only boundary.

