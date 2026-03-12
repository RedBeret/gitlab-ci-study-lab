# ADR-001 Runtime Boundary

## Status

Accepted

## Context

The lab runs on a Windows host, but Ansible and similar tooling are Linux-first. We need a repeatable local workflow that Windows users can start easily without pretending Windows is the native control plane for every tool.

## Decision

Use Windows PowerShell as the primary entrypoint and place Linux-only tooling inside Docker containers or WSL2. Docker Compose is the default path for the lab.

## Consequences

- Windows users get a one-command start path.
- Linux-only tools stay in a supported-style environment.
- The local workflow mirrors GitLab CI more closely than a Windows-native Ansible workaround would.
- Docker becomes a prerequisite for the easiest path.

