"""Deterministic corpus generator for 120 users, nested AD/IAM groups, and delegation chains."""
from __future__ import annotations

import json
from pathlib import Path

DEPARTMENTS = ("finance_ap", "platform_eng", "iam_security", "payroll_hr")


def build_reference_dataset() -> dict[str, object]:
    """Build a deterministic 120-user enterprise UAR graph with awkward benign cases."""
    group_entitlements: dict[str, list[str]] = {
        # Benign nested read-only groups (depth 1 -> 4, never toxic)
        "GRP_RO_CORP_L1": ["Portal_Read"],
        "GRP_RO_FIN_L2": ["Ledger_Read"],
        "GRP_RO_AUDIT_L3": ["Audit_Report_Read"],
        "GRP_RO_EXEC_L4": ["Dashboard_View"],
        "GRP_RO_ENG_L2": ["Repo_Read"],
        "GRP_RO_METRICS_L3": ["Metrics_Read"],
        # Finance AP nesting & service-account delegation
        "GRP_AP_CLERKS": ["AP_Creator"],
        "GRP_AP_REVIEW_HELPER": ["AP_Queue_View"],
        "GRP_FIN_LEGACY_BRIDGE": ["Invoice_Read"],
        "GRP_FIN_SVC_PROXY": ["AP_Batch_Read"],
        "GRP_FIN_APPROVAL_POOL": ["AP_Approver"],
        "SVC_AP_AUTO_APPROVER": ["AP_Approver"],
        # Platform engineering nesting & CI/CD runner delegation
        "GRP_DEV_COMMITTERS": ["Code_Committer"],
        "GRP_CI_BUILDERS": ["Artifact_Upload"],
        "GRP_RELEASE_DELEGATES": ["Release_Trigger"],
        "GRP_DEPLOY_RUNNER_POOL": ["Runner_Token"],
        "GRP_DEPLOY_ELEVATION": ["Elevation_Ticket"],
        "SVC_PROD_DEPLOY_BOT": ["Prod_Deployer"],
        "GRP_PROD_OPS_SHADOW": ["Prod_Deployer"],
        # IAM & security nesting
        "GRP_HELPDESK_IAM": ["User_Admin"],
        "GRP_SEC_OPS_BRIDGE": ["SIEM_Query"],
        "GRP_SEC_AUDIT_PROXY": ["Log_Index_Read"],
        "GRP_AUDIT_ARCHIVE_ADM": ["Audit_Log_Admin"],
        "SVC_SIEM_RETENTION_SA": ["Audit_Log_Admin"],
        # Database & backup nesting
        "GRP_DBA_CORE": ["DB_Admin"],
        "GRP_INFRA_SNAPSHOT": ["Snapshot_Trigger"],
        "GRP_BACKUP_VAULT_OPS": ["Backup_Operator"],
        # Payroll nesting
        "GRP_PAYROLL_INPUT": ["Payroll_Entry"],
        "GRP_HR_COMP_BRIDGE": ["Comp_View"],
        "GRP_PAYROLL_SIGNOFF": ["Payroll_Approve"],
        "SVC_PAYROLL_BATCH_SA": ["Payroll_Approve"],
        # Revoked / historical migration groups (used via active=False edges)
        "GRP_REVOKED_AP_BRIDGE": ["Legacy_AP_Tag"],
        "GRP_REVOKED_DEPLOY_BRIDGE": ["Legacy_Deploy_Tag"],
        "GRP_REVOKED_IAM_BRIDGE": ["Legacy_IAM_Tag"],
        "GRP_REVOKED_PAY_BRIDGE": ["Legacy_Pay_Tag"],
    }

    edges: list[dict[str, object]] = [
        # Benign 4-hop read-only chain
        {"source": "GRP_RO_CORP_L1", "target": "GRP_RO_FIN_L2",
         "edge_type": "group_nesting", "active": True},
        {"source": "GRP_RO_FIN_L2", "target": "GRP_RO_AUDIT_L3",
         "edge_type": "group_nesting", "active": True},
        {"source": "GRP_RO_AUDIT_L3", "target": "GRP_RO_EXEC_L4",
         "edge_type": "group_nesting", "active": True},
        {"source": "GRP_RO_CORP_L1", "target": "GRP_RO_ENG_L2",
         "edge_type": "group_nesting", "active": True},
        {"source": "GRP_RO_ENG_L2", "target": "GRP_RO_METRICS_L3",
         "edge_type": "group_nesting", "active": True},
        # AP depth-2 group nesting: GRP_AP_REVIEW_HELPER -> GRP_FIN_APPROVAL_POOL
        {"source": "GRP_AP_REVIEW_HELPER", "target": "GRP_FIN_APPROVAL_POOL",
         "edge_type": "group_nesting", "active": True},
        # AP depth-3 service delegation:
        # GRP_AP_CLERKS -> GRP_FIN_LEGACY_BRIDGE -> SVC_AP_AUTO_APPROVER
        {"source": "GRP_FIN_LEGACY_BRIDGE", "target": "GRP_FIN_SVC_PROXY",
         "edge_type": "group_nesting", "active": True},
        {"source": "GRP_FIN_SVC_PROXY", "target": "SVC_AP_AUTO_APPROVER",
         "edge_type": "service_delegation", "active": True},
        # Dev depth-4 service-account delegation chain:
        # GRP_RELEASE_DELEGATES -> GRP_DEPLOY_RUNNER_POOL -> GRP_DEPLOY_ELEVATION -> SVC
        {"source": "GRP_RELEASE_DELEGATES", "target": "GRP_DEPLOY_RUNNER_POOL",
         "edge_type": "group_nesting", "active": True},
        {"source": "GRP_DEPLOY_RUNNER_POOL", "target": "GRP_DEPLOY_ELEVATION",
         "edge_type": "group_nesting", "active": True},
        {"source": "GRP_DEPLOY_ELEVATION", "target": "SVC_PROD_DEPLOY_BOT",
         "edge_type": "service_delegation", "active": True},
        # Dev depth-2 direct nesting
        {"source": "GRP_CI_BUILDERS", "target": "GRP_PROD_OPS_SHADOW",
         "edge_type": "group_nesting", "active": True},
        # IAM depth-3 nesting + depth-4 service delegation
        {"source": "GRP_SEC_OPS_BRIDGE", "target": "GRP_SEC_AUDIT_PROXY",
         "edge_type": "group_nesting", "active": True},
        {"source": "GRP_SEC_AUDIT_PROXY", "target": "GRP_AUDIT_ARCHIVE_ADM",
         "edge_type": "group_nesting", "active": True},
        {"source": "GRP_AUDIT_ARCHIVE_ADM", "target": "SVC_SIEM_RETENTION_SA",
         "edge_type": "service_delegation", "active": True},
        # DB depth-2 nesting
        {"source": "GRP_INFRA_SNAPSHOT", "target": "GRP_BACKUP_VAULT_OPS",
         "edge_type": "group_nesting", "active": True},
        # Payroll depth-3 nesting + service delegation
        {"source": "GRP_HR_COMP_BRIDGE", "target": "GRP_PAYROLL_SIGNOFF",
         "edge_type": "group_nesting", "active": True},
        {"source": "GRP_PAYROLL_SIGNOFF", "target": "SVC_PAYROLL_BATCH_SA",
         "edge_type": "service_delegation", "active": True},
        # Disabled/revoked historical edges (active=False) that must NOT fire SoD!
        {"source": "GRP_REVOKED_AP_BRIDGE", "target": "GRP_FIN_APPROVAL_POOL",
         "edge_type": "group_nesting", "active": False},
        {"source": "GRP_REVOKED_DEPLOY_BRIDGE", "target": "SVC_PROD_DEPLOY_BOT",
         "edge_type": "service_delegation", "active": False},
        {"source": "GRP_REVOKED_IAM_BRIDGE", "target": "GRP_AUDIT_ARCHIVE_ADM",
         "edge_type": "group_nesting", "active": False},
        {"source": "GRP_REVOKED_PAY_BRIDGE", "target": "GRP_PAYROLL_SIGNOFF",
         "edge_type": "group_nesting", "active": False},
    ]

    users: list[dict[str, object]] = []
    uid = 1

    # 1. finance_ap (30 users): 11 hidden SoD (6 depth-2, 5 depth-3 svc delegation,
    #    plus 2 compounding with DB/Payroll), 6 revoked-edge benign, 13 nested RO benign
    for i in range(30):
        user_id = f"USR-{uid:03d}"
        uid += 1
        if i < 6:
            users.append({
                "user_id": user_id,
                "department": "finance_ap",
                "role_title": "AP Specialist",
                "direct_groups": ["GRP_AP_CLERKS", "GRP_AP_REVIEW_HELPER"],
                "direct_entitlements": ["AP_Creator"],
                "revoked_groups": [],
                "expected_hidden_sod": True,
            })
        elif i < 9:
            users.append({
                "user_id": user_id,
                "department": "finance_ap",
                "role_title": "Senior AP Analyst",
                "direct_groups": ["GRP_AP_CLERKS", "GRP_FIN_LEGACY_BRIDGE"],
                "direct_entitlements": ["AP_Creator"],
                "revoked_groups": [],
                "expected_hidden_sod": True,
            })
        elif i < 11:
            # Multi-conflict user: AP + Payroll transitive SoD
            users.append({
                "user_id": user_id,
                "department": "finance_ap",
                "role_title": "Finance Operations Lead",
                "direct_groups": [
                    "GRP_AP_CLERKS",
                    "GRP_FIN_LEGACY_BRIDGE",
                    "GRP_PAYROLL_INPUT",
                    "GRP_HR_COMP_BRIDGE",
                ],
                "direct_entitlements": ["AP_Creator", "Payroll_Entry"],
                "revoked_groups": [],
                "expected_hidden_sod": True,
            })
        elif i < 17:
            # Awkward case: terminated/revoked bridge edge (active=False)
            users.append({
                "user_id": user_id,
                "department": "finance_ap",
                "role_title": "AP Coordinator",
                "direct_groups": ["GRP_AP_CLERKS", "GRP_REVOKED_AP_BRIDGE", "GRP_RO_CORP_L1"],
                "direct_entitlements": ["AP_Creator"],
                "revoked_groups": ["GRP_REVOKED_AP_BRIDGE"],
                "expected_hidden_sod": False,
            })
        else:
            # Benign deeply nested read-only user (4 hops)
            users.append({
                "user_id": user_id,
                "department": "finance_ap",
                "role_title": "Financial Reporting Analyst",
                "direct_groups": ["GRP_RO_CORP_L1"],
                "direct_entitlements": ["Portal_Read"],
                "revoked_groups": [],
                "expected_hidden_sod": False,
            })

    # 2. platform_eng (30 users): 10 hidden SoD (including 3 multi-conflict Dev+DB),
    #    6 revoked-edge benign, 14 nested RO benign
    for i in range(30):
        user_id = f"USR-{uid:03d}"
        uid += 1
        if i < 4:
            users.append({
                "user_id": user_id,
                "department": "platform_eng",
                "role_title": "Backend Engineer",
                "direct_groups": ["GRP_DEV_COMMITTERS", "GRP_CI_BUILDERS"],
                "direct_entitlements": ["Code_Committer"],
                "revoked_groups": [],
                "expected_hidden_sod": True,
            })
        elif i < 7:
            users.append({
                "user_id": user_id,
                "department": "platform_eng",
                "role_title": "Site Reliability Engineer",
                "direct_groups": ["GRP_DEV_COMMITTERS", "GRP_RELEASE_DELEGATES"],
                "direct_entitlements": ["Code_Committer"],
                "revoked_groups": [],
                "expected_hidden_sod": True,
            })
        elif i < 10:
            # Multi-conflict: Code_Committer+Prod_Deployer AND DB_Admin+Backup_Operator
            users.append({
                "user_id": user_id,
                "department": "platform_eng",
                "role_title": "Principal Platform Engineer",
                "direct_groups": [
                    "GRP_DEV_COMMITTERS",
                    "GRP_RELEASE_DELEGATES",
                    "GRP_DBA_CORE",
                    "GRP_INFRA_SNAPSHOT",
                ],
                "direct_entitlements": ["Code_Committer", "DB_Admin"],
                "revoked_groups": [],
                "expected_hidden_sod": True,
            })
        elif i < 16:
            users.append({
                "user_id": user_id,
                "department": "platform_eng",
                "role_title": "Software Engineer",
                "direct_groups": [
                    "GRP_DEV_COMMITTERS",
                    "GRP_REVOKED_DEPLOY_BRIDGE",
                    "GRP_RO_CORP_L1",
                ],
                "direct_entitlements": ["Code_Committer"],
                "revoked_groups": ["GRP_REVOKED_DEPLOY_BRIDGE"],
                "expected_hidden_sod": False,
            })
        else:
            users.append({
                "user_id": user_id,
                "department": "platform_eng",
                "role_title": "QA Automation Engineer",
                "direct_groups": ["GRP_RO_CORP_L1"],
                "direct_entitlements": ["Repo_Read"],
                "revoked_groups": [],
                "expected_hidden_sod": False,
            })

    # 3. iam_security (30 users): 8 hidden SoD (including 2 multi-conflict IAM+DB),
    #    5 revoked-edge benign, 17 nested RO benign
    for i in range(30):
        user_id = f"USR-{uid:03d}"
        uid += 1
        if i < 6:
            users.append({
                "user_id": user_id,
                "department": "iam_security",
                "role_title": "IAM Administrator",
                "direct_groups": ["GRP_HELPDESK_IAM", "GRP_SEC_OPS_BRIDGE"],
                "direct_entitlements": ["User_Admin"],
                "revoked_groups": [],
                "expected_hidden_sod": True,
            })
        elif i < 8:
            # Multi-conflict: IAM + DB
            users.append({
                "user_id": user_id,
                "department": "iam_security",
                "role_title": "Cloud Security Architect",
                "direct_groups": [
                    "GRP_HELPDESK_IAM",
                    "GRP_SEC_OPS_BRIDGE",
                    "GRP_DBA_CORE",
                    "GRP_INFRA_SNAPSHOT",
                ],
                "direct_entitlements": ["User_Admin", "DB_Admin"],
                "revoked_groups": [],
                "expected_hidden_sod": True,
            })
        elif i < 13:
            users.append({
                "user_id": user_id,
                "department": "iam_security",
                "role_title": "Identity Support Analyst",
                "direct_groups": ["GRP_HELPDESK_IAM", "GRP_REVOKED_IAM_BRIDGE", "GRP_RO_CORP_L1"],
                "direct_entitlements": ["User_Admin"],
                "revoked_groups": ["GRP_REVOKED_IAM_BRIDGE"],
                "expected_hidden_sod": False,
            })
        else:
            users.append({
                "user_id": user_id,
                "department": "iam_security",
                "role_title": "GRC Compliance Analyst",
                "direct_groups": ["GRP_RO_CORP_L1"],
                "direct_entitlements": ["Audit_Report_Read"],
                "revoked_groups": [],
                "expected_hidden_sod": False,
            })

    # 4. payroll_hr (30 users): 5 hidden SoD (1 multi-conflict Payroll+AP),
    #    5 revoked-edge benign, 20 nested RO benign
    for i in range(30):
        user_id = f"USR-{uid:03d}"
        uid += 1
        if i < 4:
            users.append({
                "user_id": user_id,
                "department": "payroll_hr",
                "role_title": "Payroll Specialist",
                "direct_groups": ["GRP_PAYROLL_INPUT", "GRP_HR_COMP_BRIDGE"],
                "direct_entitlements": ["Payroll_Entry"],
                "revoked_groups": [],
                "expected_hidden_sod": True,
            })
        elif i == 4:
            users.append({
                "user_id": user_id,
                "department": "payroll_hr",
                "role_title": "Payroll Operations Manager",
                "direct_groups": [
                    "GRP_PAYROLL_INPUT",
                    "GRP_HR_COMP_BRIDGE",
                    "GRP_AP_CLERKS",
                    "GRP_AP_REVIEW_HELPER",
                ],
                "direct_entitlements": ["Payroll_Entry", "AP_Creator"],
                "revoked_groups": [],
                "expected_hidden_sod": True,
            })
        elif i < 10:
            users.append({
                "user_id": user_id,
                "department": "payroll_hr",
                "role_title": "HRIS Analyst",
                "direct_groups": ["GRP_PAYROLL_INPUT", "GRP_REVOKED_PAY_BRIDGE", "GRP_RO_CORP_L1"],
                "direct_entitlements": ["Payroll_Entry"],
                "revoked_groups": ["GRP_REVOKED_PAY_BRIDGE"],
                "expected_hidden_sod": False,
            })
        else:
            users.append({
                "user_id": user_id,
                "department": "payroll_hr",
                "role_title": "People Operations Partner",
                "direct_groups": ["GRP_RO_CORP_L1"],
                "direct_entitlements": ["Portal_Read"],
                "revoked_groups": [],
                "expected_hidden_sod": False,
            })

    return {
        "schema_version": "1.0",
        "corpus_seed": 20260401,
        "group_entitlements": group_entitlements,
        "edges": edges,
        "users": users,
    }


def write_reference_dataset(path: Path) -> None:
    payload = build_reference_dataset()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    write_reference_dataset(Path(__file__).resolve().parents[2] / "data" / "uar_graph.json")
    print("Wrote data/uar_graph.json")
