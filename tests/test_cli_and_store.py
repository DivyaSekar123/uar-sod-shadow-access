"""Tests for CLI exit codes, diagnostic table formatting, and SQLite analytical views."""
from __future__ import annotations

import contextlib
import io
import json
from pathlib import Path
import tempfile
import unittest

from uar_sod.cli import main as cli_main
from uar_sod.store import query_view

ROOT = Path(__file__).resolve().parent.parent


class TestCliAndSqliteStore(unittest.TestCase):
    def _run_cli(self, argv: list[str]) -> tuple[int, str, str]:
        out_buf = io.StringIO()
        err_buf = io.StringIO()
        with contextlib.redirect_stdout(out_buf), contextlib.redirect_stderr(err_buf):
            code = cli_main(argv)
        return code, out_buf.getvalue(), err_buf.getvalue()

    def test_advisory_compare_exits_zero_and_prints_table(self) -> None:
        code, out, _ = self._run_cli(["audit", "--compare"])
        self.assertEqual(code, 0)
        self.assertIn("finance_ap", out)
        self.assertIn("28.33%", out)

    def test_strict_mode_exits_one_on_hidden_sod_breach(self) -> None:
        code, out, _ = self._run_cli(["audit", "--strict"])
        self.assertEqual(code, 1)
        self.assertIn("STRICT GATE: FAIL", out)

    def test_unknown_department_exits_two(self) -> None:
        code, _, err = self._run_cli(["audit", "--department", "nonexistent_dept"])
        self.assertEqual(code, 2)
        self.assertIn("INPUT CONTRACT ERROR", err)

    def test_missing_data_file_exits_two(self) -> None:
        code, _, err = self._run_cli(["audit", "--data", "/tmp/no_such_uar_file.json"])
        self.assertEqual(code, 2)
        self.assertIn("INPUT CONTRACT ERROR", err)

    def test_missing_policy_file_exits_two(self) -> None:
        code, _, err = self._run_cli(["audit", "--policy", "/tmp/no_such_policy.json"])
        self.assertEqual(code, 2)
        self.assertIn("INPUT CONTRACT ERROR", err)

    def test_department_filter_cli_outputs_single_department(self) -> None:
        code, out, _ = self._run_cli(["audit", "--department", "payroll_hr", "--compare"])
        self.assertEqual(code, 0)
        self.assertIn("payroll_hr", out)
        self.assertIn("16.67%", out)

    def test_export_json_writes_complete_summary(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            out_json = Path(tmp) / "report.json"
            code, _, _ = self._run_cli(["audit", "--export-json", str(out_json)])
            self.assertEqual(code, 0)
            data = json.loads(out_json.read_text(encoding="utf-8"))
            self.assertEqual(data["total_users"], 120)
            self.assertEqual(data["hidden_sod_users"], 34)

    def test_export_db_populates_all_three_sqlite_views(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            db_path = Path(tmp) / "uar_sod.sqlite3"
            code, _, _ = self._run_cli(["audit", "--export-db", str(db_path)])
            self.assertEqual(code, 0)
            self.assertTrue(db_path.exists())

            depts = query_view(db_path, "v_sod_by_department")
            self.assertEqual(len(depts), 4)
            self.assertEqual(sum(int(r["hidden_sod_users"]) for r in depts), 34)

            pairs = query_view(db_path, "v_toxic_pair_counts")
            self.assertEqual(len(pairs), 5)
            self.assertEqual(sum(int(r["conflict_count"]) for r in pairs), 42)

            prio = query_view(db_path, "v_remediation_priority")
            self.assertEqual(len(prio), 34)
            self.assertGreaterEqual(int(prio[0]["risk_score"]), int(prio[-1]["risk_score"]))

            # Overwriting an existing DB path succeeds cleanly
            code2, _, _ = self._run_cli(["audit", "--export-db", str(db_path)])
            self.assertEqual(code2, 0)

    def test_query_view_rejects_unsupported_view_name(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            db_path = Path(tmp) / "uar_sod.sqlite3"
            self._run_cli(["audit", "--export-db", str(db_path)])
            with self.assertRaises(ValueError):
                query_view(db_path, "sqlite_master")
