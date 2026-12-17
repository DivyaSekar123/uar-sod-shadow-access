-- SQLite schema and analytical views for uar-sod-shadow-access

CREATE TABLE IF NOT EXISTS user_audits (
    user_id TEXT PRIMARY KEY,
    department TEXT NOT NULL,
    role_title TEXT NOT NULL,
    direct_entitlement_count INTEGER NOT NULL,
    effective_entitlement_count INTEGER NOT NULL,
    flat_uar_pass INTEGER NOT NULL,
    transitive_sod_pass INTEGER NOT NULL,
    max_chain_depth INTEGER NOT NULL,
    revoked_edges_skipped INTEGER NOT NULL,
    risk_score INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS sod_findings (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id TEXT NOT NULL,
    department TEXT NOT NULL,
    pair_id TEXT NOT NULL,
    framework_ref TEXT NOT NULL,
    left_entitlement TEXT NOT NULL,
    right_entitlement TEXT NOT NULL,
    left_path TEXT NOT NULL,
    right_path TEXT NOT NULL,
    max_hop_depth INTEGER NOT NULL,
    via_service_account INTEGER NOT NULL,
    severity TEXT NOT NULL,
    risk_weight INTEGER NOT NULL,
    FOREIGN KEY (user_id) REFERENCES user_audits(user_id)
);

CREATE VIEW IF NOT EXISTS v_sod_by_department AS
SELECT
    department,
    COUNT(*) AS total_users,
    SUM(flat_uar_pass) AS flat_uar_passes,
    SUM(transitive_sod_pass) AS transitive_passes,
    SUM(CASE WHEN flat_uar_pass = 1 AND transitive_sod_pass = 0 THEN 1 ELSE 0 END)
        AS hidden_sod_users,
    ROUND(
        100.0 * SUM(CASE WHEN flat_uar_pass = 1 AND transitive_sod_pass = 0 THEN 1 ELSE 0 END)
        / COUNT(*),
        2
    ) AS hidden_sod_rate_pct
FROM user_audits
GROUP BY department
ORDER BY hidden_sod_rate_pct DESC, department ASC;

CREATE VIEW IF NOT EXISTS v_toxic_pair_counts AS
SELECT
    pair_id,
    framework_ref,
    severity,
    COUNT(*) AS conflict_count,
    SUM(via_service_account) AS delegation_chain_count,
    MAX(max_hop_depth) AS deepest_hop
FROM sod_findings
GROUP BY pair_id, framework_ref, severity
ORDER BY conflict_count DESC, pair_id ASC;

CREATE VIEW IF NOT EXISTS v_remediation_priority AS
SELECT
    u.user_id,
    u.department,
    u.role_title,
    u.risk_score,
    u.max_chain_depth,
    COUNT(f.id) AS conflict_count,
    GROUP_CONCAT(f.pair_id, ',') AS conflict_pairs
FROM user_audits u
JOIN sod_findings f ON f.user_id = u.user_id
GROUP BY u.user_id, u.department, u.role_title, u.risk_score, u.max_chain_depth
ORDER BY u.risk_score DESC, conflict_count DESC, u.user_id ASC;
