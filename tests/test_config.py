"""Tests for policy configuration loading and validation."""
from __future__ import annotations

import json
from pathlib import Path
import tempfile
import unittest

from uar_sod.config import PolicyConfigError, load_policy

ROOT = Path(__file__).resolve().parent.parent


class TestPolicyConfig(unittest.TestCase):
    def test_default_policy_loads_all_five_toxic_pairs(self) -> None:
        policy = load_policy(ROOT / "configs" / "policy.json")
        self.assertEqual(len(policy.toxic_pairs), 5)
        self.assertEqual(policy.max_depth, 6)
        self.assertTrue(policy.ignore_revoked_edges)
        self.assertFalse(policy.strict_mode)

    def test_missing_policy_file_raises_policy_config_error(self) -> None:
        with self.assertRaises(PolicyConfigError):
            load_policy(ROOT / "configs" / "does_not_exist.json")

    def test_malformed_json_raises_policy_config_error(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "bad.json"
            p.write_text("{not valid json", encoding="utf-8")
            with self.assertRaises(PolicyConfigError):
                load_policy(p)

    def test_non_object_root_raises_policy_config_error(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "list.json"
            p.write_text("[]", encoding="utf-8")
            with self.assertRaises(PolicyConfigError):
                load_policy(p)

    def _write_mutated(self, tmp: str, mutator) -> Path:
        base = json.loads((ROOT / "configs" / "policy.json").read_text(encoding="utf-8"))
        mutator(base)
        p = Path(tmp) / "policy.json"
        p.write_text(json.dumps(base), encoding="utf-8")
        return p

    def test_missing_required_keys_each_raise_error(self) -> None:
        keys = (
            "max_depth",
            "strict_mode",
            "max_transitive_sod_rate_pct",
            "ignore_revoked_edges",
            "minutes_per_flagged_user",
            "toxic_pairs",
        )
        for key in keys:
            with self.subTest(missing_key=key), tempfile.TemporaryDirectory() as tmp:
                p = self._write_mutated(tmp, lambda d, k=key: d.pop(k))
                with self.assertRaises(PolicyConfigError):
                    load_policy(p)

    def test_max_depth_zero_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            p = self._write_mutated(tmp, lambda d: d.__setitem__("max_depth", 0))
            with self.assertRaises(PolicyConfigError):
                load_policy(p)

    def test_max_depth_above_sixteen_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            p = self._write_mutated(tmp, lambda d: d.__setitem__("max_depth", 17))
            with self.assertRaises(PolicyConfigError):
                load_policy(p)

    def test_non_boolean_strict_mode_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            p = self._write_mutated(tmp, lambda d: d.__setitem__("strict_mode", "yes"))
            with self.assertRaises(PolicyConfigError):
                load_policy(p)

    def test_non_boolean_ignore_revoked_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            p = self._write_mutated(tmp, lambda d: d.__setitem__("ignore_revoked_edges", 1))
            with self.assertRaises(PolicyConfigError):
                load_policy(p)

    def test_negative_threshold_rate_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            p = self._write_mutated(
                tmp, lambda d: d.__setitem__("max_transitive_sod_rate_pct", -1.0)
            )
            with self.assertRaises(PolicyConfigError):
                load_policy(p)

    def test_threshold_rate_above_hundred_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            p = self._write_mutated(
                tmp, lambda d: d.__setitem__("max_transitive_sod_rate_pct", 101.0)
            )
            with self.assertRaises(PolicyConfigError):
                load_policy(p)

    def test_non_positive_minutes_per_flagged_user_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            p = self._write_mutated(
                tmp, lambda d: d.__setitem__("minutes_per_flagged_user", 0.0)
            )
            with self.assertRaises(PolicyConfigError):
                load_policy(p)

    def test_empty_toxic_pairs_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            p = self._write_mutated(tmp, lambda d: d.__setitem__("toxic_pairs", []))
            with self.assertRaises(PolicyConfigError):
                load_policy(p)

    def test_non_object_toxic_pair_entry_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            p = self._write_mutated(tmp, lambda d: d.__setitem__("toxic_pairs", ["bad"]))
            with self.assertRaises(PolicyConfigError):
                load_policy(p)

    def test_toxic_pair_missing_field_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            p = self._write_mutated(
                tmp, lambda d: d["toxic_pairs"][0].pop("framework_ref")
            )
            with self.assertRaises(PolicyConfigError):
                load_policy(p)
