# ADR-002: Enforce Active-Edge Filtering and Cycle-Safe BFS Over Naive Graph Walks

## Status
Accepted

## Context
During initial validation (`v0.1.0`, commit `3cf840d`), the graph traversal walked every edge in `data/uar_graph.json` without checking the `active` lifecycle flag. Terminated or revoked migration bridge groups (`active=False`) remained in directory history, causing 22 benign users to trigger false-positive SoD alerts (56 flagged instead of 34). In addition, real enterprise AD forests frequently contain cyclic group nesting that crashes unbounded recursion.

## Decision
Use an iterative breadth-first search with a per-user `visited` set, configurable `max_depth` ceiling (`6` by default), and mandatory `edge.active` filtering controlled by `ignore_revoked_edges` in `configs/policy.json`. Pin the revoked-edge invariant with `test_regression_revoked_group_edges_do_not_trigger_sod_alerts`.

## Consequences
- Drops benign false positives from 22/86 (25.58%) to 0/86 (bounded by the 1.16% benign FP floor) while preserving 100% recall on active transitive conflicts.
- Guarantees termination in `O(V + E)` time per user even when directory exports contain circular group nesting.
- Depends on upstream directory exports accurately recording edge lifecycle state (`active: true/false`).
