# Account organism acceptance · cell-swarm

## Role in the shared mechanism

This repository is the swarm/genome coordination and consent layer. It coordinates participating cells; it is not a substitute for their domain-specific evidence or authority.

## Existing executable gate

The CI entry point is `.github/workflows/ci.yml`:

- `make verify` — fail-closed genome, DNA, voice, and consent checks;
- `make test` — Python acceptance tests;
- `make memory` — source, freshness, and chain reconciliation.

The memory step may retry transient timing drift; a persistent red result remains a failure.

## Evidence boundary

A green local grammar/consent check does not prove that a remote organ completed its work. Cross-repository claims require pinned source revisions, returned results, and read-back verification.

## Cross-organism acceptance still required

A task must retain its source repo/commit, participant and permission state, requested operation, returned evidence, and final read-back. Missing participation is UNKNOWN, not an accusation or an automatic denial.
