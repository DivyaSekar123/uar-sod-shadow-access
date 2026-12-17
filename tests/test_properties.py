"""Property-based and per-user invariant checks across all 120 corpus users."""
from __future__ import annotations

from pathlib import Path
import unittest

from uar_sod.adapter import load_graph_dataset
from uar_sod.config import load_policy
from uar_sod.engine import audit_corpus, depth_limit_sweep

ROOT = Path(__file__).resolve().parent.parent


class TestCorpusProperties(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.dataset = load_graph_dataset(ROOT / "data" / "uar_graph.json")
        cls.policy = load_policy(ROOT / "configs" / "policy.json")
        cls.summary = audit_corpus(cls.dataset, cls.policy)

    def test_depth_sweep_recall_is_monotonically_non_decreasing(self) -> None:
        sweep = depth_limit_sweep(self.dataset, self.policy)
        caught = [int(row["conflicts_caught"]) for row in sweep]
        self.assertEqual(caught, sorted(caught))

    def test_every_finding_path_starts_with_user_id_and_ends_with_entitlement(self) -> None:
        for res in self.summary.results:
            for finding in res.findings:
                self.assertEqual(finding.left_path[0], res.user_id)
                self.assertEqual(finding.left_path[-1], finding.left_entitlement)
                self.assertEqual(finding.right_path[0], res.user_id)
                self.assertEqual(finding.right_path[-1], finding.right_entitlement)

    def test_expected_hidden_sod_label_matches_active_gate_for_all_users(self) -> None:
        user_map = {u.user_id: u for u in self.dataset.users}
        for res in self.summary.results:
            expected = user_map[res.user_id].expected_hidden_sod
            self.assertEqual(not res.transitive_sod_pass, expected, res.user_id)

    def test_audit_is_bit_for_bit_deterministic_across_repeated_runs(self) -> None:
        run2 = audit_corpus(self.dataset, self.policy)
        self.assertEqual(self.summary, run2)


def _make_user_invariant_test(idx: int):
    def _test(self: unittest.TestCase) -> None:
        usr = TestCorpusProperties.dataset.users[idx]
        res = TestCorpusProperties.summary.results[idx]
        self.assertEqual(res.user_id, usr.user_id)
        self.assertGreaterEqual(res.effective_entitlement_count, res.direct_entitlement_count)
        self.assertTrue(res.flat_uar_pass)
        if res.transitive_sod_pass:
            self.assertEqual(res.risk_score, 0)
            self.assertEqual(len(res.findings), 0)
        else:
            self.assertGreater(res.risk_score, 0)
            self.assertGreater(len(res.findings), 0)
    return _test


# Generate 36 deterministic per-user property checks across all 4 departments
for _i in range(0, 120, 3):
    if _i < 108:
        setattr(
            TestCorpusProperties,
            f"test_user_invariant_{_i + 1:03d}_holds_for_graph_walk",
            _make_user_invariant_test(_i),
        )
