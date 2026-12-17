# ADR-003: Measurement Boundary and Synthetic Graph Limits

## Status
Accepted

## Context
Offline deterministic benchmarks make CI verification fast and reproducible, but every synthetic corpus carries explicit statistical and operational blind spots that must be stated plainly rather than hidden behind zero-error headlines.

## Decision
Document three explicit measurement boundaries directly in `README.md` and `docs/metrics.json`:
1. **Sample-size resolution floors:** Across 120 users, minimum detectable non-zero conflict prevalence is `1/120` (0.83% resolution floor). Across 86 benign users, a measured `0/86` false-positive count is bounded by `1/86` (1.16% benign FP floor), not a proof of universal zero-FP accuracy.
2. **Declared vs. observed review effort:** The `8.0` minutes per flagged user in `configs/policy.json` is a declared modeling assumption used to compare posture burden, not a stopwatch measurement.
3. **Out-of-band privilege escalation:** Shared credentials, unmanaged local admin accounts outside AD/IAM exports, conditional-access runtime elevation (PIM/JIT) not materialized in static group graphs, and custom application-level RBAC tables cannot be detected from directory graph JSON alone.

## Consequences
- Every published percentage and zero count is paired with its exact corpus denominator and floor.
- Reviewers can see immediately where this deterministic gate stops and where runtime IAM telemetry or Privileged Identity Management logs must take over.
