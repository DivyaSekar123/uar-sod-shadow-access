"""SQLite persistence layer applying data/uar_sod_schema.sql and analytical views."""
from __future__ import annotations

from pathlib import Path
import sqlite3

from uar_sod.models import AuditSummary

SCHEMA_PATH = Path(__file__).resolve().parents[2] / "data" / "uar_sod_schema.sql"


def export_sqlite(summary: AuditSummary, db_path: Path) -> Path:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    if db_path.exists():
        db_path.unlink()
    conn = sqlite3.connect(str(db_path))
    try:
        conn.executescript(SCHEMA_PATH.read_text(encoding="utf-8"))
        for res in summary.results:
            conn.execute(
                """
                INSERT INTO user_audits (
                    user_id, department, role_title, direct_entitlement_count,
                    effective_entitlement_count, flat_uar_pass, transitive_sod_pass,
                    max_chain_depth, revoked_edges_skipped, risk_score
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    res.user_id,
                    res.department,
                    res.role_title,
                    res.direct_entitlement_count,
                    res.effective_entitlement_count,
                    int(res.flat_uar_pass),
                    int(res.transitive_sod_pass),
                    res.max_chain_depth,
                    res.revoked_edges_skipped,
                    res.risk_score,
                ),
            )
            for finding in res.findings:
                conn.execute(
                    """
                    INSERT INTO sod_findings (
                        user_id, department, pair_id, framework_ref,
                        left_entitlement, right_entitlement, left_path, right_path,
                        max_hop_depth, via_service_account, severity, risk_weight
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        finding.user_id,
                        finding.department,
                        finding.pair_id,
                        finding.framework_ref,
                        finding.left_entitlement,
                        finding.right_entitlement,
                        " -> ".join(finding.left_path),
                        " -> ".join(finding.right_path),
                        finding.max_hop_depth,
                        int(finding.via_service_account),
                        finding.severity,
                        finding.risk_weight,
                    ),
                )
        conn.commit()
    finally:
        conn.close()
    return db_path


def query_view(db_path: Path, view_name: str) -> list[dict[str, object]]:
    allowed = {"v_sod_by_department", "v_toxic_pair_counts", "v_remediation_priority"}
    if view_name not in allowed:
        raise ValueError(f"Unsupported view name: {view_name}")
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    try:
        rows = conn.execute(f"SELECT * FROM {view_name}").fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()
