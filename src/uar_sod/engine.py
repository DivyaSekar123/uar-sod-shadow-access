"""Transitive graph walk and Segregation of Duties (SoD) conflict detection engine."""
from __future__ import annotations

from collections import deque

from uar_sod.config import PolicyConfig
from uar_sod.models import (
    AuditSummary,
    DepartmentStats,
    EffectiveGrant,
    GraphDataset,
    GroupEdge,
    SoDFinding,
    UserAuditResult,
    UserRecord,
)


def _build_adjacency(edges: tuple[GroupEdge, ...]) -> dict[str, list[GroupEdge]]:
    adj: dict[str, list[GroupEdge]] = {}
    for edge in edges:
        adj.setdefault(edge.source, []).append(edge)
    return adj


def resolve_effective_grants(
    user: UserRecord,
    dataset: GraphDataset,
    max_depth: int,
    ignore_revoked: bool = True,
) -> tuple[dict[str, EffectiveGrant], int, int]:
    """BFS over direct memberships, nested AD/IAM groups, and service-account delegations."""
    adj = _build_adjacency(dataset.edges)
    grants: dict[str, EffectiveGrant] = {}
    max_chain_depth = 0
    revoked_skipped = 0

    for ent in user.direct_entitlements:
        grants[ent] = EffectiveGrant(
            entitlement=ent,
            path=(user.user_id, ent),
            hop_depth=1,
            via_service_account=False,
        )
        max_chain_depth = max(max_chain_depth, 1)

    queue: deque[tuple[str, tuple[str, ...], int, bool]] = deque()
    visited: set[str] = set()
    for grp in user.direct_groups:
        queue.append((grp, (user.user_id, grp), 1, False))
        visited.add(grp)

    while queue:
        node, path, depth, via_svc = queue.popleft()
        max_chain_depth = max(max_chain_depth, depth)
        for ent in dataset.group_entitlements.get(node, ()):
            if ent not in grants or depth < grants[ent].hop_depth:
                grants[ent] = EffectiveGrant(
                    entitlement=ent,
                    path=path + (ent,),
                    hop_depth=depth,
                    via_service_account=via_svc,
                )
        if depth >= max_depth:
            continue
        for edge in adj.get(node, ()):
            if ignore_revoked and not edge.active:
                revoked_skipped += 1
                continue
            if edge.target in visited:
                continue
            visited.add(edge.target)
            next_via_svc = via_svc or (edge.edge_type == "service_delegation")
            queue.append((edge.target, path + (edge.target,), depth + 1, next_via_svc))

    return grants, max_chain_depth, revoked_skipped


def evaluate_user(
    user: UserRecord,
    dataset: GraphDataset,
    policy: PolicyConfig,
    max_depth_override: int | None = None,
    ignore_revoked_override: bool | None = None,
) -> UserAuditResult:
    """Evaluate flat direct UAR vs transitive SoD conflicts for a single user."""
    depth_limit = policy.max_depth if max_depth_override is None else max_depth_override
    ignore_revoked = (
        policy.ignore_revoked_edges
        if ignore_revoked_override is None
        else ignore_revoked_override
    )
    direct_set = set(user.direct_entitlements)
    for grp in user.direct_groups:
        direct_set.update(dataset.group_entitlements.get(grp, ()))

    flat_conflict = False
    for pair in policy.toxic_pairs:
        if pair.left_entitlement in direct_set and pair.right_entitlement in direct_set:
            flat_conflict = True
            break

    grants, max_chain_depth, skipped_revoked = resolve_effective_grants(
        user, dataset, depth_limit, ignore_revoked=ignore_revoked
    )

    findings: list[SoDFinding] = []
    for pair in policy.toxic_pairs:
        if pair.left_entitlement in grants and pair.right_entitlement in grants:
            left_g = grants[pair.left_entitlement]
            right_g = grants[pair.right_entitlement]
            findings.append(
                SoDFinding(
                    user_id=user.user_id,
                    department=user.department,
                    pair_id=pair.pair_id,
                    framework_ref=pair.framework_ref,
                    left_entitlement=pair.left_entitlement,
                    right_entitlement=pair.right_entitlement,
                    left_path=left_g.path,
                    right_path=right_g.path,
                    max_hop_depth=max(left_g.hop_depth, right_g.hop_depth),
                    via_service_account=(
                        left_g.via_service_account or right_g.via_service_account
                    ),
                    severity=pair.severity,
                    risk_weight=pair.risk_weight,
                )
            )

    risk_score = sum(f.risk_weight for f in findings)
    return UserAuditResult(
        user_id=user.user_id,
        department=user.department,
        role_title=user.role_title,
        direct_entitlement_count=len(direct_set),
        effective_entitlement_count=len(grants),
        flat_uar_pass=not flat_conflict,
        transitive_sod_pass=len(findings) == 0,
        max_chain_depth=max_chain_depth,
        revoked_edges_skipped=skipped_revoked,
        risk_score=risk_score,
        findings=tuple(findings),
    )


def audit_corpus(
    dataset: GraphDataset,
    policy: PolicyConfig,
    department: str | None = None,
    max_depth_override: int | None = None,
    ignore_revoked_override: bool | None = None,
) -> AuditSummary:
    """Audit all users (or one department) and summarize flat vs transitive SoD gaps."""
    selected = (
        dataset.users
        if department is None
        else tuple(u for u in dataset.users if u.department == department)
    )
    results = tuple(
        evaluate_user(
            u,
            dataset,
            policy,
            max_depth_override=max_depth_override,
            ignore_revoked_override=ignore_revoked_override,
        )
        for u in selected
    )
    total = len(results)
    flat_passes = sum(1 for r in results if r.flat_uar_pass)
    trans_passes = sum(1 for r in results if r.transitive_sod_pass)
    hidden = sum(1 for r in results if r.flat_uar_pass and not r.transitive_sod_pass)
    rate = round(100.0 * hidden / total, 2) if total else 0.0
    total_findings = sum(len(r.findings) for r in results)
    multi = sum(1 for r in results if len(r.findings) >= 2)
    deleg_findings = sum(
        1 for r in results for f in r.findings if f.via_service_account
    )
    revoked_skipped = sum(r.revoked_edges_skipped for r in results)

    dept_names = sorted({r.department for r in results})
    dept_stats: list[DepartmentStats] = []
    for dname in dept_names:
        d_rows = [r for r in results if r.department == dname]
        d_tot = len(d_rows)
        d_flat = sum(1 for r in d_rows if r.flat_uar_pass)
        d_trans = sum(1 for r in d_rows if r.transitive_sod_pass)
        d_hidden = sum(1 for r in d_rows if r.flat_uar_pass and not r.transitive_sod_pass)
        d_rate = round(100.0 * d_hidden / d_tot, 2) if d_tot else 0.0
        dept_stats.append(
            DepartmentStats(
                department=dname,
                total_users=d_tot,
                flat_uar_passes=d_flat,
                transitive_passes=d_trans,
                hidden_sod_users=d_hidden,
                hidden_sod_rate_pct=d_rate,
            )
        )

    return AuditSummary(
        total_users=total,
        flat_uar_passes=flat_passes,
        transitive_passes=trans_passes,
        hidden_sod_users=hidden,
        hidden_sod_rate_pct=rate,
        total_findings=total_findings,
        multi_conflict_users=multi,
        delegation_chain_findings=deleg_findings,
        revoked_edges_skipped=revoked_skipped,
        departments=tuple(dept_stats),
        results=results,
    )


def evaluate_postures(
    dataset: GraphDataset,
    policy: PolicyConfig,
) -> list[dict[str, object]]:
    """Compare four UAR review postures on missed conflicts, false positives, and review hours."""
    expected_sod = {u.user_id for u in dataset.users if u.expected_hidden_sod}
    postures = [
        ("flat_uar_only", 1, True),
        ("depth_2_bounded_walk", 2, True),
        ("active_transitive_gate", policy.max_depth, True),
        ("naive_unfiltered_graph", policy.max_depth, False),
    ]
    rows: list[dict[str, object]] = []
    for name, depth, ignore_revoked in postures:
        summary = audit_corpus(
            dataset,
            policy,
            max_depth_override=depth,
            ignore_revoked_override=ignore_revoked,
        )
        flagged_ids = {r.user_id for r in summary.results if not r.transitive_sod_pass}
        leaked = len(expected_sod - flagged_ids)
        false_pos = len(flagged_ids - expected_sod)
        review_hours = round(len(flagged_ids) * policy.minutes_per_flagged_user / 60.0, 2)
        rows.append(
            {
                "posture": name,
                "max_depth": depth,
                "ignore_revoked_edges": ignore_revoked,
                "flagged_users": len(flagged_ids),
                "conflicts_leaked": leaked,
                "benign_false_positives": false_pos,
                "review_hours": review_hours,
            }
        )
    return rows


def depth_limit_sweep(
    dataset: GraphDataset,
    policy: PolicyConfig,
    depths: tuple[int, ...] = (1, 2, 3, 4, 5, 6),
) -> list[dict[str, object]]:
    """Measure conflict detection recall across bounded recursion depths."""
    expected_sod = {u.user_id for u in dataset.users if u.expected_hidden_sod}
    total_true = len(expected_sod)
    rows: list[dict[str, object]] = []
    for d in depths:
        summary = audit_corpus(
            dataset,
            policy,
            max_depth_override=d,
            ignore_revoked_override=True,
        )
        caught = sum(
            1
            for r in summary.results
            if not r.transitive_sod_pass and r.user_id in expected_sod
        )
        missed = total_true - caught
        miss_rate = round(100.0 * missed / total_true, 2) if total_true else 0.0
        rows.append(
            {
                "depth_limit": d,
                "conflicts_caught": caught,
                "conflicts_missed": missed,
                "miss_rate_pct": miss_rate,
            }
        )
    return rows
