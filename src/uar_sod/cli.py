"""Command-line interface for transitive UAR Segregation of Duties (SoD) audits."""
from __future__ import annotations

import argparse
from dataclasses import asdict
import json
from pathlib import Path
import sys

from uar_sod.adapter import InputContractError, load_graph_dataset
from uar_sod.config import PolicyConfigError, load_policy
from uar_sod.engine import audit_corpus
from uar_sod.models import AuditSummary
from uar_sod.store import export_sqlite

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_DATA = ROOT / "data" / "uar_graph.json"
DEFAULT_POLICY = ROOT / "configs" / "policy.json"


def format_comparison_table(summary: AuditSummary) -> str:
    lines = [
        "DEPARTMENT     | USERS | FLAT UAR PASS | TRANSITIVE PASS | HIDDEN SOD | HIDDEN RATE",
        "---------------+-------+---------------+-----------------+------------+------------",
    ]
    for d in summary.departments:
        lines.append(
            f"{d.department:<14} | {d.total_users:>5} | {d.flat_uar_passes:>13} | "
            f"{d.transitive_passes:>15} | {d.hidden_sod_users:>10} | "
            f"{d.hidden_sod_rate_pct:>9.2f}%"
        )
    lines.append(
        "---------------+-------+---------------+-----------------+------------+------------"
    )
    lines.append(
        f"{'TOTAL':<14} | {summary.total_users:>5} | {summary.flat_uar_passes:>13} | "
        f"{summary.transitive_passes:>15} | {summary.hidden_sod_users:>10} | "
        f"{summary.hidden_sod_rate_pct:>9.2f}%"
    )
    lines.append(
        f"Findings: {summary.total_findings} total | "
        f"multi-conflict users: {summary.multi_conflict_users} | "
        f"delegation chains: {summary.delegation_chain_findings} | "
        f"revoked edges skipped: {summary.revoked_edges_skipped}"
    )
    return "\n".join(lines)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="uar-sod",
        description="Deterministic transitive SoD and nested shadow access audit gate.",
    )
    sub = parser.add_subparsers(dest="command", required=True)
    audit_p = sub.add_parser("audit", help="Run flat UAR vs transitive SoD audit.")
    audit_p.add_argument("--data", type=Path, default=DEFAULT_DATA)
    audit_p.add_argument("--policy", type=Path, default=DEFAULT_POLICY)
    audit_p.add_argument("--department", type=str, default=None)
    audit_p.add_argument("--compare", action="store_true")
    audit_p.add_argument("--strict", action="store_true")
    audit_p.add_argument("--export-db", type=Path, default=None)
    audit_p.add_argument("--export-json", type=Path, default=None)
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    try:
        policy = load_policy(args.policy)
        dataset = load_graph_dataset(args.data)
    except (PolicyConfigError, InputContractError) as exc:
        print(f"INPUT CONTRACT ERROR: {exc}", file=sys.stderr)
        return 2

    if args.department is not None:
        known = {u.department for u in dataset.users}
        if args.department not in known:
            print(f"INPUT CONTRACT ERROR: unknown department '{args.department}'", file=sys.stderr)
            return 2

    summary = audit_corpus(dataset, policy, department=args.department)

    if args.export_db is not None:
        export_sqlite(summary, args.export_db)
        print(f"Exported SQLite audit database to {args.export_db}")

    if args.export_json is not None:
        args.export_json.parent.mkdir(parents=True, exist_ok=True)
        args.export_json.write_text(
            json.dumps(asdict(summary), indent=2) + "\n", encoding="utf-8"
        )
        print(f"Exported JSON audit report to {args.export_json}")

    if args.compare or (args.export_db is None and args.export_json is None):
        print(format_comparison_table(summary))

    strict_active = args.strict or policy.strict_mode
    if strict_active and summary.hidden_sod_rate_pct > policy.max_transitive_sod_rate_pct:
        print(
            f"STRICT GATE: FAIL (hidden SoD rate {summary.hidden_sod_rate_pct:.2f}% "
            f"exceeds threshold {policy.max_transitive_sod_rate_pct:.2f}%)"
        )
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
