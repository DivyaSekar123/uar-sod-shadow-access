<p align="center">
  <img src="docs/banner.svg" alt="uar-sod-shadow-access hero banner" width="100%">
</p>

<p align="center">
  <a href="https://github.com/DivyaSekar123/uar-sod-shadow-access/actions/workflows/ci.yml"><img src="https://github.com/DivyaSekar123/uar-sod-shadow-access/actions/workflows/ci.yml/badge.svg" alt="CI"></a>
  <a href="https://DivyaSekar123.github.io/uar-sod-shadow-access/"><img src="https://img.shields.io/badge/Interactive-Explorer-0284c7" alt="Interactive Explorer"></a>
  <a href="pyproject.toml"><img src="https://img.shields.io/badge/Python-3.11%20|%203.12%20|%203.13-3776ab" alt="Python"></a>
  <a href="docs/metrics.json"><img src="https://img.shields.io/badge/Tests-96%20passing-16a34a" alt="Tests"></a>
  <a href="docs/metrics.json"><img src="https://img.shields.io/badge/Coverage-99.33%25-16a34a" alt="Coverage"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-MIT-475569" alt="License"></a>
</p>

<p align="center">
  <strong>A deterministic, offline transitive Segregation of Duties (SoD) and nested shadow access gate for User Access Reviews across AD/IAM group hierarchies and service-account delegation chains.</strong>
</p>

## The structural impossibility

Flat User Access Reviews (UAR) list direct group memberships per application, so they cannot detect transitive Segregation of Duties (SoD) conflicts inherited through nested AD/IAM groups or service-account delegation chains. Three questions this repository answers that a flat UAR spreadsheet cannot:

1. Across 120 enterprise users who all pass direct-membership UAR sign-off, how many still hold toxic SoD pairs through nested groups or delegated service accounts?
2. How much false-positive alert fatigue occurs when a graph scanner ignores disabled/revoked directory edges (`active=False`), and how many conflicts leak when traversal depth is capped at 2 hops?
3. Which exact inheritance chains (`user -> group -> ... -> service_account -> entitlement`) and multi-conflict users should IAM teams sever first?

## Uncomfortable numbers first

On the committed 4-department enterprise graph (**120 users**, all passing flat direct UAR review, zero external runtime dependencies):

- **34 hidden SoD users** slip past flat UAR sign-off (**28.33% of flat UAR passes**): `120/120` direct UAR passes drop to **86/120 transitive passes** once active-edge graph traversal executes.
- **Compounding toxic access:** **42 total conflict findings** across 5 toxic SoD pairs (`SOX-404`, `SOC2-CC8.1`, `ISO27001-A9.2`, `PCIDSS-7.2`), including **8 multi-conflict users** and **11 service-account delegation** chain findings.
- **Shallow scanners miss deep chains:** capping recursion at depth 2 misses **12 of 34 hidden SoD users** (`35.29%` miss rate), while a flat 1-hop review misses all `34` (`100.0%`).
- **Every zero carries a resolution floor:** across 120 users, the minimum detectable non-zero conflict rate is `1/120` (**0.83% resolution floor**). With **22 revoked edges skipped**, benign false positives drop from **22/86 benign false positives** (v0.1.0 bug) to **0/86**, bounded by `1/86` (**1.16% benign FP floor**).

All figures are verified by **96 tests** at **99.33% line coverage** and three deterministic experiments, re-checked directly against this README by `tools/check_numbers.py` in CI.

## Quickstart

Prerequisites: Python 3.11+ (zero external runtime packages; `pyyaml` is optional for workflow YAML validation, and `matplotlib`/`pillow`/`ffmpeg` are only required to regenerate charts, social preview cards, and terminal replay videos).

```bash
git clone https://github.com/DivyaSekar123/uar-sod-shadow-access.git
cd uar-sod-shadow-access

# 1. Produce the headline flat-UAR vs transitive-SoD comparison table (offline)
PYTHONPATH=src python3 -m uar_sod.cli audit --compare

# 2. Enforce strict CI gate mode (exits 1 when hidden SoD rate exceeds policy threshold)
PYTHONPATH=src python3 -m uar_sod.cli audit --strict

# 3. Export findings into SQLite and inspect analytical views
PYTHONPATH=src python3 -m uar_sod.cli audit --export-db /tmp/uar_sod.sqlite3

# 4. Run the complete offline verification gate (Unix/macOS or Windows cmd.exe)
make verify
# On Windows without GNU make:
verify.bat
```

## 1. Flat UAR review misses 34 hidden SoD users across all 4 departments

Evaluating the same 120 users under direct-group UAR sign-off versus active-edge transitive graph traversal (`docs/experiments/exp1_flat_vs_transitive.json`) exposes concentrated shadow risk in finance and platform engineering:

| Department | Users | Flat UAR Pass | Transitive Pass | Hidden SoD Users | Hidden Rate |
| --- | ---: | ---: | ---: | ---: | ---: |
| `finance_ap` | 30 | 30 | 19 | 11 | 36.67% |
| `platform_eng` | 30 | 30 | 20 | 10 | 33.33% |
| `iam_security` | 30 | 30 | 22 | 8 | 26.67% |
| `payroll_hr` | 30 | 30 | 25 | 5 | 16.67% |
| **TOTAL** | **120** | **120** | **86** | **34** | **28.33%** |

Breaking down the **42 total conflict findings** by toxic SoD rule highlights where service-account delegation amplifies financial and deployment blast radius:

| Pair ID | Framework Ref | Toxic Entitlement Pair | Severity | Findings | Via Service Account |
| --- | --- | --- | --- | ---: | ---: |
| `SOD-AP-01` | `SOX-404-AP` | `AP_Creator` + `AP_Approver` | critical | 12 | 5 |
| `SOD-DEV-02` | `SOC2-CC8.1` | `Code_Committer` + `Prod_Deployer` | critical | 10 | 6 |
| `SOD-IAM-03` | `ISO27001-A9.2` | `User_Admin` + `Audit_Log_Admin` | high | 8 | 0 |
| `SOD-PAY-05` | `SOX-404-PAY` | `Payroll_Entry` + `Payroll_Approve` | critical | 7 | 0 |
| `SOD-DB-04` | `PCIDSS-7.2` | `DB_Admin` + `Backup_Operator` | high | 5 | 0 |

## 2. Pricing the UAR posture trade-off: leakage vs. revoked-edge noise

Every access-review posture trades missed toxic combinations against analyst review fatigue (`docs/experiments/exp2_posture_tradeoff.json`). Review hours use the declared policy assumption of `8.0` minutes per flagged user (`configs/policy.json`), so user counts and rates remain the machine-independent headline figures:

| Review Posture | Flagged Users | Conflicts Leaked | Benign False Positives | Review Load (Declared) |
| --- | ---: | ---: | ---: | ---: |
| `flat_uar_only` (depth 1) | 0 | 34 | 0 | 0.00h |
| `depth_2_bounded_walk` | 22 | 12 | 0 | 2.93h |
| `active_transitive_gate` (depth 6) | 34 | 0 | 0 | 4.53h |
| `naive_unfiltered_graph` (v0.1.0 bug) | 56 | 0 | 22 | 7.47h |

Walking revoked historical edges catches all 34 real conflicts only by inflating analyst load to `7.47h` with 22 false alarms, whereas active-edge transitive gating catches all 34 conflicts with `0/86` benign false positives (`4.53h` review).

## 3. Capping traversal depth at 2 hops misses 35.29% of hidden SoD conflicts

Sweeping bounded recursion limits from 1 hop (flat UAR) to 6 hops (`docs/experiments/exp3_depth_limit_sweep.json`) shows why shallow 2-hop directory scripts miss multi-stage service-account delegations:

| Depth Limit (Hops) | Conflicts Caught | Conflicts Missed | Miss Rate |
| ---: | ---: | ---: | ---: |
| 1 (Flat UAR) | 0 | 34 | 100.00% |
| 2 | 22 | 12 | 35.29% |
| 3 | 31 | 3 | 8.82% |
| 4 | 34 | 0 | 0.00% |
| 5 | 34 | 0 | 0.00% |
| 6 | 34 | 0 | 0.00% |

## The bug the measurement found

In the initial working build (commit `3cf840d`, tagged `v0.1.0`), `resolve_effective_grants` walked every edge in `data/uar_graph.json` without checking `edge.active`. Running `audit --compare` immediately revealed inflated alerts: 22 benign users still listed in historical migration bridge groups (`GRP_REVOKED_*` with `active=False` downstream links) triggered **22/86 benign false positives** (`56` users flagged instead of `34`, inflating review burden from `4.53h` to `7.47h`).

Commit `8a112ce` fixed the graph traversal to skip inactive edges when `ignore_revoked_edges` is enabled (recording **22 revoked edges skipped** in the audit summary). Benign false positives dropped from `22/86` to **0/86** (bounded by the **1.16% benign FP floor**), and `test_regression_revoked_group_edges_do_not_trigger_sod_alerts` permanently pins this invariant (see [`ADR-002`](docs/adr/ADR-002-active-edge-filtering-and-cycle-safe-bfs-over-naive-recursion.md)).

## Architecture

<p align="center">
  <img src="docs/architecture.svg" alt="Architecture diagram of uar-sod-shadow-access" width="100%">
</p>

```text
data/uar_graph.json  --+
configs/policy.json  --+--> adapter.py + config.py (exit 2 on invalid schema)
                                   |
                                   v
                            engine.py (active-edge BFS + 5 toxic SoD pairs)
                              |---> cli.py (--compare, --strict exit 0/1)
                              |---> store.py (SQLite views: v_sod_by_department, ...)
                              |---> docs/metrics.json + docs/index.html (Pages Explorer)
```

## Evidence

### Department hidden SoD gaps, posture trade-offs, and depth sweep

<p align="center">
  <img src="docs/charts/department_hidden_sod.png" alt="Flat UAR passes vs transitive SoD gate passes by department" width="100%">
</p>

<p align="center">
  <img src="docs/charts/posture_and_depth_sweep.png" alt="Review posture trade-off and depth-limit miss rate sweep" width="100%">
</p>

### Executive audit report preview (contrast-verified verdict badge)

Generated directly from `docs/metrics.json` and `docs/experiments/exp1_flat_vs_transitive.json` by `tools/render_charts.py`, which records verified verdict-badge contrast (`#ffffff` on `#be123c`) in [`docs/screenshots/manifest.json`](docs/screenshots/manifest.json):

<p align="center">
  <img src="docs/screenshots/audit_report_preview.png" alt="Executive transitive SoD report preview with verified verdict badge" width="100%">
</p>

### Real captured CLI stdout replay

Captured from live CLI execution by `tools/record_demo.py`, paced by measured wall time (see [`docs/video/manifest.json`](docs/video/manifest.json) for exact commands, exit codes, and durations, or download [`docs/demo.mp4`](docs/demo.mp4)):

<p align="center">
  <img src="docs/demo.gif" alt="Real CLI stdout replay showing department comparison, strict exit code 1, finance_ap drilldown, and test run" width="100%">
</p>

## Corpus and awkward cases

The committed deterministic corpus (`data/uar_graph.json`, 120 users across 4 departments) deliberately includes realistic directory edge cases:

- **Deep benign read-only nesting:** 64 benign users inherit entitlements through a 4-hop read-only hierarchy (`GRP_RO_CORP_L1 -> GRP_RO_FIN_L2 -> GRP_RO_AUDIT_L3 -> GRP_RO_EXEC_L4`) that must pass with zero SoD alerts.
- **Revoked migration bridges:** 22 benign users belong to historical bridge groups whose downstream edges are marked `active=False`; naive graph walks misfire on every one of them.
- **Service-account delegation chains:** 11 findings require traversing 3-hop or 4-hop chains ending in `SVC_AP_AUTO_APPROVER` or `SVC_PROD_DEPLOY_BOT`.
- **Compounding multi-conflict users:** 8 senior operations and platform roles simultaneously violate two distinct toxic SoD pairs.

## What this cannot measure

Recorded in full in [`ADR-003`](docs/adr/ADR-003-measurement-boundary-and-synthetic-graph-limits.md):

- **Sample-size resolution bounds:** A zero count across 86 benign users rules out false-positive rates above `1/86` (**1.16% benign FP floor**), and corpus size caps overall prevalence resolution at `1/120` (**0.83% resolution floor**).
- **Declared vs. observed review effort:** The `8.0` minutes per flagged user in `configs/policy.json` is a declared comparison assumption, not a timed IAM field study.
- **Out-of-band privilege escalation:** Shared credentials, unmanaged local admin accounts outside AD/IAM exports, just-in-time (JIT/PIM) runtime elevations not present in static graphs, and application-internal RBAC overrides cannot be detected from directory graph JSON alone.

## Layout, exit codes, and reproduction

```text
configs/policy.json             # 5 toxic SoD pairs, max_depth, strict_mode, ignore_revoked_edges
data/uar_sod_schema.sql         # SQLite schema + 3 analytical views
data/uar_graph.json             # Committed deterministic 120-user identity graph corpus
scripts/query_uar_sod.sql       # Reusable SQL queries for exported audit DBs
scripts/verify_offline.sh       # Unix offline verification wrapper
verify.bat                      # Windows Command Prompt offline verification script
src/uar_sod/                    # Core library (models, config, fixtures, adapter, engine, store, cli)
experiments/run_all.py          # 3 deterministic experiments -> docs/experiments/*.json
tools/                          # Test runner, linter, hygiene gate, receipts, renderers, demo recorder
docs/                           # Banner, architecture SVG, charts, screenshot, demo GIF/MP4, ADRs, Explorer
```

CLI exit codes separate policy breaches from broken directory exports:

- `0`: Audit completed in advisory mode, or hidden SoD rate within configured policy threshold.
- `1`: Strict policy breach (`--strict` or `"strict_mode": true` when hidden SoD rate exceeds `max_transitive_sod_rate_pct`).
- `2`: Input contract failure (missing file, malformed JSON, missing required keys, duplicate `user_id`, or unknown department).

```bash
make hygiene      # Zero em dashes, zero AI trailers, zero forbidden files, valid YAML, badge URL casing
make lint         # AST syntax validation + 100-char line length check
make test         # 96 property-named unittest cases + AST line coverage (junit.xml, coverage.json)
make receipts     # Regenerate docs/metrics.json and verify anchored phrases in README.md
make verify       # Runs hygiene, lint, test, and check_numbers.py against committed docs/metrics.json
```

## Tech stack and ADRs

| Component | Role | Why chosen here |
| --- | --- | --- |
| Python 3.11+ stdlib | Cycle-safe BFS graph engine & CLI | Zero external dependencies for air-gapped audit laptops and deterministic CI |
| SQLite (`uar_sod_schema.sql`) | Persisted remediation views | Enables instant ad-hoc SQL prioritization without provisioning a graph database |
| JSON wire adapter (`adapter.py`) | Directory export validation | Decouples SoD logic from live AD/Okta/AWS IAM credentials and API rate limits |
| Matplotlib, Pillow & FFmpeg | Charts, screenshot, social card, replay | Reproducible offline evidence artifacts with zero browser flakiness |

- [ADR-001: Audit Transitive Identity Graphs Rather Than Flat UAR Exports](docs/adr/ADR-001-transitive-graph-walk-over-flat-uar-exports.md)
- [ADR-002: Enforce Active-Edge Filtering and Cycle-Safe BFS Over Naive Graph Walks](docs/adr/ADR-002-active-edge-filtering-and-cycle-safe-bfs-over-naive-recursion.md)
- [ADR-003: Measurement Boundary and Synthetic Graph Limits](docs/adr/ADR-003-measurement-boundary-and-synthetic-graph-limits.md)

## The Pivot and future work

**Out of scope (the Pivot):** Live LDAP/Graph API connectors (Microsoft Entra ID, Okta, AWS IAM Identity Center) and continuous event-driven SIEM ingestion are intentionally excluded. Trigger condition to add them: an enterprise directory exceeding roughly 50,000 active identities where nightly batch graph exports lag behind emergency access revocations.

Next logical v2 milestones:

- Add a Microsoft Entra ID / Okta JSON converter feeding directly into `adapter.py`.
- Model time-bound Privileged Identity Management (PIM) eligible-vs-active role assignments.
- Track first v2 operational metric: **mean time to sever highest-fanout toxic bridge edges** per quarterly UAR cycle.
