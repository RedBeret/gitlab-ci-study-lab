# ADR-003 Local Parity With CI

## Status

Accepted

## Context

GitLab CI is easier to understand when the same logic can be run locally in the same order. Windows users also need a predictable entrypoint that does not require reading the pipeline first.

## Decision

Create a `Makefile` for Linux environments and wrap it with PowerShell scripts for Windows users. The local `ci-local` flow mirrors the GitLab stages: validate, render, deploy, verify, then package artifacts.

## Consequences

- Local troubleshooting is faster because users can rerun the same logical sequence outside GitLab.
- The repo teaches artifact flow and manual gates without requiring a hosted lab.
- There is some duplication between GitLab job definitions and Make targets, but the learning value outweighs it.

