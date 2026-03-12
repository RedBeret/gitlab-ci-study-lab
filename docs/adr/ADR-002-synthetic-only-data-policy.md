# ADR-002 Synthetic-Only Data Policy

## Status

Accepted

## Context

This repo is meant for learning. Real device data, real credentials, proprietary images, or copied production configs would add unnecessary risk and make sharing harder.

## Decision

Use only synthetic hostnames, RFC5737 example IPs, fake serials, fake usernames, and local-only `.env` values. Reject non-synthetic intent during validation.

## Consequences

- The repo is safer to share and easier to reset.
- Learners practice good hygiene from the start.
- The simulator can enforce the policy automatically with validation logic.
- The lab intentionally avoids realism that depends on private or regulated data.

