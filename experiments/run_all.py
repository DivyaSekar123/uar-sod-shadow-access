"""Run all three deterministic experiments and write JSON outputs to docs/experiments/."""
from __future__ import annotations

from dataclasses import asdict
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from uar_sod.adapter import load_graph_dataset  # noqa: E402
from uar_sod.config import load_policy  # noqa: E402
from uar_sod.engine import audit_corpus, depth_limit_sweep, evaluate_postures  # noqa: E402


def main() -> int:
    dataset = load_graph_dataset(ROOT / "data" / "uar_graph.json")
    policy = load_policy(ROOT / "configs" / "policy.json")
    out_dir = ROOT / "docs" / "experiments"
    out_dir.mkdir(parents=True, exist_ok=True)

    summary = audit_corpus(dataset, policy)
    pair_counts: dict[str, dict[str, object]] = {}
    for pair in policy.toxic_pairs:
        pair_counts[pair.pair_id] = {
            "pair_id": pair.pair_id,
            "framework_ref": pair.framework_ref,
            "left_entitlement": pair.left_entitlement,
            "right_entitlement": pair.right_entitlement,
            "severity": pair.severity,
            "conflict_count": 0,
            "delegation_chain_count": 0,
        }
    for res in summary.results:
        for finding in res.findings:
            entry = pair_counts[finding.pair_id]
            entry["conflict_count"] = int(entry["conflict_count"]) + 1
            if finding.via_service_account:
                entry["delegation_chain_count"] = int(entry["delegation_chain_count"]) + 1

    exp1 = {
        "experiment": "exp1_flat_vs_transitive",
        "total_users": summary.total_users,
        "flat_uar_passes": summary.flat_uar_passes,
        "transitive_passes": summary.transitive_passes,
        "hidden_sod_users": summary.hidden_sod_users,
        "hidden_sod_rate_pct": summary.hidden_sod_rate_pct,
        "total_findings": summary.total_findings,
        "multi_conflict_users": summary.multi_conflict_users,
        "delegation_chain_findings": summary.delegation_chain_findings,
        "revoked_edges_skipped": summary.revoked_edges_skipped,
        "departments": [asdict(d) for d in summary.departments],
        "toxic_pair_breakdown": list(pair_counts.values()),
    }
    (out_dir / "exp1_flat_vs_transitive.json").write_text(
        json.dumps(exp1, indent=2) + "\n", encoding="utf-8"
    )

    exp2 = {
        "experiment": "exp2_posture_tradeoff",
        "minutes_per_flagged_user": policy.minutes_per_flagged_user,
        "postures": evaluate_postures(dataset, policy),
    }
    (out_dir / "exp2_posture_tradeoff.json").write_text(
        json.dumps(exp2, indent=2) + "\n", encoding="utf-8"
    )

    exp3 = {
        "experiment": "exp3_depth_limit_sweep",
        "total_true_conflicts": summary.hidden_sod_users,
        "sweep": depth_limit_sweep(dataset, policy),
    }
    (out_dir / "exp3_depth_limit_sweep.json").write_text(
        json.dumps(exp3, indent=2) + "\n", encoding="utf-8"
    )

    print(
        f"Experiments complete: {summary.hidden_sod_users}/{summary.total_users} "
        f"hidden SoD users ({summary.hidden_sod_rate_pct:.2f}%)"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
