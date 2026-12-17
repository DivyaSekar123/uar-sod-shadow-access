"""Aggregate experiment JSONs and coverage.json into docs/metrics.json with README anchors."""
from __future__ import annotations

import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent.parent


def main() -> int:
    exp1 = json.loads((ROOT / "docs/experiments/exp1_flat_vs_transitive.json").read_text("utf-8"))
    exp2 = json.loads((ROOT / "docs/experiments/exp2_posture_tradeoff.json").read_text("utf-8"))
    exp3 = json.loads((ROOT / "docs/experiments/exp3_depth_limit_sweep.json").read_text("utf-8"))
    cov = json.loads((ROOT / "coverage.json").read_text("utf-8"))

    posture_map = {p["posture"]: p for p in exp2["postures"]}
    sweep_map = {int(s["depth_limit"]): s for s in exp3["sweep"]}

    total_users = int(exp1["total_users"])
    hidden_users = int(exp1["hidden_sod_users"])
    trans_passes = int(exp1["transitive_passes"])
    hidden_rate = float(exp1["hidden_sod_rate_pct"])
    benign_users = trans_passes
    res_floor = round(100.0 / total_users, 2)
    fp_floor = round(100.0 / benign_users, 2)

    naive_fp = int(posture_map["naive_unfiltered_graph"]["benign_false_positives"])
    active_fp = int(posture_map["active_transitive_gate"]["benign_false_positives"])
    depth2_missed = int(sweep_map[2]["conflicts_missed"])
    depth2_miss_rate = float(sweep_map[2]["miss_rate_pct"])
    depth1_missed = int(sweep_map[1]["conflicts_missed"])

    tests_run = int(cov["tests_run"])
    line_cov = float(cov["line_coverage_pct"])

    anchors = [
        f"{total_users} users",
        f"{hidden_users} hidden SoD users",
        f"{hidden_rate:.2f}% of flat UAR passes",
        f"{trans_passes}/{total_users} transitive passes",
        f"{exp1['total_findings']} total conflict findings",
        f"{exp1['multi_conflict_users']} multi-conflict users",
        f"{exp1['delegation_chain_findings']} service-account delegation",
        f"{exp1['revoked_edges_skipped']} revoked edges skipped",
        f"{naive_fp}/{benign_users} benign false positives",
        f"{active_fp}/{benign_users}",
        f"{depth2_missed} of {hidden_users} hidden SoD users",
        f"{depth2_miss_rate:.2f}%",
        f"{res_floor:.2f}% resolution floor",
        f"{fp_floor:.2f}% benign FP floor",
        f"{tests_run} tests",
        f"{line_cov:.2f}% line coverage",
    ]

    metrics = {
        "repo": "uar-sod-shadow-access",
        "total_users": total_users,
        "flat_uar_passes": int(exp1["flat_uar_passes"]),
        "transitive_passes": trans_passes,
        "hidden_sod_users": hidden_users,
        "hidden_sod_rate_pct": hidden_rate,
        "total_findings": int(exp1["total_findings"]),
        "multi_conflict_users": int(exp1["multi_conflict_users"]),
        "delegation_chain_findings": int(exp1["delegation_chain_findings"]),
        "revoked_edges_skipped": int(exp1["revoked_edges_skipped"]),
        "naive_benign_fp": naive_fp,
        "active_benign_fp": active_fp,
        "benign_users": benign_users,
        "depth1_missed": depth1_missed,
        "depth2_missed": depth2_missed,
        "depth2_miss_rate_pct": depth2_miss_rate,
        "resolution_floor_pct": res_floor,
        "benign_fp_floor_pct": fp_floor,
        "tests_run": tests_run,
        "line_coverage_pct": line_cov,
        "readme_anchors": anchors,
    }
    (ROOT / "docs" / "metrics.json").write_text(
        json.dumps(metrics, indent=2) + "\n", encoding="utf-8"
    )
    print(f"Wrote docs/metrics.json with {len(anchors)} anchored phrases.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
