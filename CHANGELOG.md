# Changelog

All notable changes to `uar-sod-shadow-access` are documented here.

## [1.0.0] - 2026-12-17
- Published full technical case study `README.md` with 16 machine-checked anchored receipts verified by `tools/check_numbers.py`.
- Completed Phase 4 Forensics Audit (fresh-clone offline `make verify` and break-the-checker mutation verification).

## [0.3.0] - 2026-12-17
- Added GitHub Actions CI matrix across Python 3.11, 3.12, and 3.13 (`fail-fast: false`).
- Added three Architecture Decision Records (`ADR-001` through `ADR-003`).
- Generated dark hero banner (`docs/banner.svg`), light architecture diagram (`docs/architecture.svg`), two matplotlib charts, contrast-verified executive report screenshot, 1280x640 OpenGraph social preview, real CLI stdout replay (`docs/demo.gif`, `docs/demo.mp4`), and zero-CDN interactive Explorer (`docs/index.html`).

## [0.2.0] - 2026-12-17
- Added 96 property-named unit tests achieving 99.33% AST line coverage, including pinned regression test `test_regression_revoked_group_edges_do_not_trigger_sod_alerts`.
- Added three deterministic experiments (`exp1_flat_vs_transitive.json`, `exp2_posture_tradeoff.json`, `exp3_depth_limit_sweep.json`) and receipts tooling (`tools/collect_metrics.py`, `tools/check_numbers.py`).

## [0.1.0] - 2026-12-17
- Implemented core transitive BFS SoD engine, offline JSON wire adapter, SQLite schema with three analytical views, CLI (`--compare`, `--strict`, `--export-db`, `--export-json`), and deterministic 120-user corpus.
- Subsequent fix (`8a112ce`) filtered revoked group edges (`active=False`) during graph traversal, eliminating 22/86 benign false positives.
