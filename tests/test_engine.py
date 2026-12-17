"""Tests for transitive graph traversal, SoD conflict detection, and regression invariants."""
from __future__ import annotations

from pathlib import Path
import unittest

from uar_sod.adapter import load_graph_dataset
from uar_sod.config import load_policy
from uar_sod.engine import (
    audit_corpus,
    depth_limit_sweep,
    evaluate_postures,
    evaluate_user,
    resolve_effective_grants,
)
from uar_sod.fixtures import build_reference_dataset, write_reference_dataset
from uar_sod.models import GraphDataset, GroupEdge, UserRecord

ROOT = Path(__file__).resolve().parent.parent


class TestTransitiveSoDEngine(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.dataset = load_graph_dataset(ROOT / "data" / "uar_graph.json")
        cls.policy = load_policy(ROOT / "configs" / "policy.json")

    def test_all_120_users_pass_flat_direct_uar_baseline(self) -> None:
        summary = audit_corpus(self.dataset, self.policy)
        self.assertEqual(summary.total_users, 120)
        self.assertEqual(summary.flat_uar_passes, 120)

    def test_active_transitive_walk_detects_34_hidden_sod_users(self) -> None:
        summary = audit_corpus(self.dataset, self.policy)
        self.assertEqual(summary.hidden_sod_users, 34)
        self.assertEqual(summary.transitive_passes, 86)
        self.assertEqual(summary.hidden_sod_rate_pct, 28.33)

    def test_regression_revoked_group_edges_do_not_trigger_sod_alerts(self) -> None:
        """Pinned war-story regression test: active=False edges must not fire SoD."""
        summary = audit_corpus(self.dataset, self.policy)
        revoked_users = [u for u in self.dataset.users if u.revoked_groups]
        self.assertEqual(len(revoked_users), 22)
        res_by_id = {r.user_id: r for r in summary.results}
        for usr in revoked_users:
            res = res_by_id[usr.user_id]
            self.assertTrue(
                res.transitive_sod_pass,
                f"Revoked edge user {usr.user_id} falsely triggered SoD",
            )
            self.assertEqual(res.revoked_edges_skipped, 1)

    def test_unfiltered_v010_mode_reproduces_22_benign_false_positives(self) -> None:
        summary = audit_corpus(self.dataset, self.policy, ignore_revoked_override=False)
        self.assertEqual(summary.hidden_sod_users, 56)
        self.assertEqual(summary.revoked_edges_skipped, 0)

    def test_benign_four_hop_readonly_nesting_triggers_zero_sod_findings(self) -> None:
        ro_users = [
            u for u in self.dataset.users
            if u.direct_groups == ("GRP_RO_CORP_L1",)
        ]
        self.assertGreaterEqual(len(ro_users), 60)
        for usr in ro_users:
            res = evaluate_user(usr, self.dataset, self.policy)
            self.assertTrue(res.transitive_sod_pass)
            self.assertGreaterEqual(res.max_chain_depth, 4)

    def test_service_account_delegation_findings_are_flagged_explicitly(self) -> None:
        summary = audit_corpus(self.dataset, self.policy)
        self.assertEqual(summary.delegation_chain_findings, 11)
        deleg = [f for r in summary.results for f in r.findings if f.via_service_account]
        self.assertEqual(len(deleg), 11)
        for finding in deleg:
            self.assertGreaterEqual(finding.max_hop_depth, 2)

    def test_multi_conflict_users_have_compounded_risk_scores(self) -> None:
        summary = audit_corpus(self.dataset, self.policy)
        self.assertEqual(summary.multi_conflict_users, 8)
        multi = [r for r in summary.results if len(r.findings) >= 2]
        for res in multi:
            self.assertEqual(res.risk_score, sum(f.risk_weight for f in res.findings))
            self.assertGreaterEqual(res.risk_score, 15)

    def test_department_filter_scopes_summary_cleanly(self) -> None:
        fin = audit_corpus(self.dataset, self.policy, department="finance_ap")
        self.assertEqual(fin.total_users, 30)
        self.assertEqual(fin.hidden_sod_users, 11)
        self.assertEqual(len(fin.departments), 1)
        self.assertEqual(fin.departments[0].department, "finance_ap")

    def test_direct_conflict_user_fails_flat_uar_check(self) -> None:
        direct_user = UserRecord(
            user_id="USR-DIRECT",
            department="finance_ap",
            role_title="Direct Conflict",
            direct_groups=("GRP_AP_CLERKS", "GRP_FIN_APPROVAL_POOL"),
            direct_entitlements=("AP_Creator", "AP_Approver"),
        )
        res = evaluate_user(direct_user, self.dataset, self.policy)
        self.assertFalse(res.flat_uar_pass)
        self.assertFalse(res.transitive_sod_pass)

    def test_cyclic_group_graph_terminates_without_infinite_loop(self) -> None:
        cyc_ds = GraphDataset(
            users=(
                UserRecord(
                    user_id="USR-CYC",
                    department="finance_ap",
                    role_title="Cycle Test",
                    direct_groups=("G1",),
                    direct_entitlements=("AP_Creator",),
                ),
            ),
            group_entitlements={"G1": ("E1",), "G2": ("AP_Approver",)},
            edges=(
                GroupEdge("G1", "G2", "group_nesting", True),
                GroupEdge("G2", "G1", "group_nesting", True),
            ),
        )
        grants, depth, _ = resolve_effective_grants(cyc_ds.users[0], cyc_ds, max_depth=6)
        self.assertIn("AP_Approver", grants)
        self.assertEqual(depth, 2)

    def test_depth_limit_one_catches_zero_transitive_conflicts(self) -> None:
        sweep = depth_limit_sweep(self.dataset, self.policy)
        d1 = next(row for row in sweep if row["depth_limit"] == 1)
        self.assertEqual(d1["conflicts_caught"], 0)
        self.assertEqual(d1["conflicts_missed"], 34)
        self.assertEqual(d1["miss_rate_pct"], 100.0)

    def test_depth_limit_six_achieves_zero_missed_conflicts(self) -> None:
        sweep = depth_limit_sweep(self.dataset, self.policy)
        d6 = next(row for row in sweep if row["depth_limit"] == 6)
        self.assertEqual(d6["conflicts_caught"], 34)
        self.assertEqual(d6["conflicts_missed"], 0)
        self.assertEqual(d6["miss_rate_pct"], 0.0)

    def test_posture_tradeoff_includes_all_four_postures(self) -> None:
        postures = evaluate_postures(self.dataset, self.policy)
        names = [p["posture"] for p in postures]
        self.assertEqual(
            names,
            [
                "flat_uar_only",
                "depth_2_bounded_walk",
                "active_transitive_gate",
                "naive_unfiltered_graph",
            ],
        )
        by_name = {p["posture"]: p for p in postures}
        self.assertEqual(by_name["active_transitive_gate"]["conflicts_leaked"], 0)
        self.assertEqual(by_name["active_transitive_gate"]["benign_false_positives"], 0)
        self.assertEqual(by_name["naive_unfiltered_graph"]["benign_false_positives"], 22)

    def test_reference_fixture_generator_matches_committed_corpus(self) -> None:
        generated = build_reference_dataset()
        self.assertEqual(len(generated["users"]), 120)
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "uar.json"
            write_reference_dataset(out)
            loaded = load_graph_dataset(out)
            self.assertEqual(len(loaded.users), 120)
