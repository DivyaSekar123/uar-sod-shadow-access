"""Tests for the offline UAR graph wire adapter contract."""
from __future__ import annotations

import json
from pathlib import Path
import tempfile
import unittest

from uar_sod.adapter import InputContractError, load_graph_dataset

ROOT = Path(__file__).resolve().parent.parent


class TestGraphAdapter(unittest.TestCase):
    def _mutate(self, tmp: str, fn) -> Path:
        raw = json.loads((ROOT / "data" / "uar_graph.json").read_text(encoding="utf-8"))
        fn(raw)
        p = Path(tmp) / "graph.json"
        p.write_text(json.dumps(raw), encoding="utf-8")
        return p

    def test_committed_corpus_loads_120_users(self) -> None:
        ds = load_graph_dataset(ROOT / "data" / "uar_graph.json")
        self.assertEqual(len(ds.users), 120)
        self.assertGreater(len(ds.edges), 10)
        self.assertGreater(len(ds.group_entitlements), 15)

    def test_missing_dataset_file_raises_contract_error(self) -> None:
        with self.assertRaises(InputContractError):
            load_graph_dataset(ROOT / "data" / "missing.json")

    def test_malformed_json_raises_contract_error(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "bad.json"
            p.write_text("{bad", encoding="utf-8")
            with self.assertRaises(InputContractError):
                load_graph_dataset(p)

    def test_non_object_dataset_root_raises_contract_error(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "arr.json"
            p.write_text("[1, 2]", encoding="utf-8")
            with self.assertRaises(InputContractError):
                load_graph_dataset(p)

    def test_missing_top_level_keys_rejected(self) -> None:
        for key in ("users", "group_entitlements", "edges"):
            with self.subTest(key=key), tempfile.TemporaryDirectory() as tmp:
                p = self._mutate(tmp, lambda d, k=key: d.pop(k))
                with self.assertRaises(InputContractError):
                    load_graph_dataset(p)

    def test_invalid_group_entitlements_type_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            p = self._mutate(tmp, lambda d: d.__setitem__("group_entitlements", []))
            with self.assertRaises(InputContractError):
                load_graph_dataset(p)

    def test_non_string_entitlement_entry_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            p = self._mutate(
                tmp, lambda d: d["group_entitlements"].__setitem__("GRP_X", [123])
            )
            with self.assertRaises(InputContractError):
                load_graph_dataset(p)

    def test_non_list_edges_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            p = self._mutate(tmp, lambda d: d.__setitem__("edges", {}))
            with self.assertRaises(InputContractError):
                load_graph_dataset(p)

    def test_non_object_edge_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            p = self._mutate(tmp, lambda d: d.__setitem__("edges", ["bad"]))
            with self.assertRaises(InputContractError):
                load_graph_dataset(p)

    def test_edge_missing_required_key_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            p = self._mutate(tmp, lambda d: d["edges"][0].pop("active"))
            with self.assertRaises(InputContractError):
                load_graph_dataset(p)

    def test_unsupported_edge_type_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            p = self._mutate(
                tmp, lambda d: d["edges"][0].__setitem__("edge_type", "unknown_link")
            )
            with self.assertRaises(InputContractError):
                load_graph_dataset(p)

    def test_non_boolean_edge_active_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            p = self._mutate(tmp, lambda d: d["edges"][0].__setitem__("active", "true"))
            with self.assertRaises(InputContractError):
                load_graph_dataset(p)

    def test_empty_users_list_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            p = self._mutate(tmp, lambda d: d.__setitem__("users", []))
            with self.assertRaises(InputContractError):
                load_graph_dataset(p)

    def test_non_object_user_entry_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            p = self._mutate(tmp, lambda d: d.__setitem__("users", ["bad"]))
            with self.assertRaises(InputContractError):
                load_graph_dataset(p)

    def test_user_missing_required_key_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            p = self._mutate(tmp, lambda d: d["users"][0].pop("department"))
            with self.assertRaises(InputContractError):
                load_graph_dataset(p)

    def test_duplicate_user_id_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            p = self._mutate(
                tmp, lambda d: d["users"][1].__setitem__("user_id", d["users"][0]["user_id"])
            )
            with self.assertRaises(InputContractError):
                load_graph_dataset(p)

    def test_non_list_direct_groups_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            p = self._mutate(tmp, lambda d: d["users"][0].__setitem__("direct_groups", "GRP_A"))
            with self.assertRaises(InputContractError):
                load_graph_dataset(p)

    def test_non_list_direct_entitlements_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            p = self._mutate(
                tmp, lambda d: d["users"][0].__setitem__("direct_entitlements", "AP_Creator")
            )
            with self.assertRaises(InputContractError):
                load_graph_dataset(p)
