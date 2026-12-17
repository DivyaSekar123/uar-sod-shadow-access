# ADR-001: Audit Transitive Identity Graphs Rather Than Flat UAR Exports

## Status
Accepted

## Context
Quarterly User Access Reviews (UAR) typically export a flat table of direct group memberships per application. Reviewers sign off on direct role assignments, yet modern Active Directory, Okta, and cloud IAM estates grant effective privileges through nested security groups and service-account delegation chains.

## Decision
Represent identity memberships, group nesting edges, and service-account delegation edges as an explicit directed graph (`data/uar_graph.json`) evaluated by a deterministic BFS traversal (`src/uar_sod/engine.py`) against five configured toxic Segregation of Duties (SoD) pairs (`configs/policy.json`). Persist findings to SQLite analytical views (`data/uar_sod_schema.sql`) for remediation ranking.

## Consequences
- Exposes 34 hidden SoD users (28.33% of flat UAR passes) across 120 users who all pass flat direct UAR review.
- Produces exact inheritance paths (`user -> group -> ... -> service_account -> entitlement`) so access owners know which bridge edge to sever.
- Requires exporting group-to-group and delegation edges alongside direct user memberships; flat CSV user lists alone are insufficient.
