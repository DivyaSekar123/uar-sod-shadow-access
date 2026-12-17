"""Typed domain models for UAR group graphs, delegation chains, and SoD audit findings."""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class ToxicPair:
    pair_id: str
    framework_ref: str
    left_entitlement: str
    right_entitlement: str
    severity: str
    risk_weight: int


@dataclass(frozen=True)
class GroupEdge:
    source: str
    target: str
    edge_type: str  # "group_nesting" or "service_delegation"
    active: bool = True


@dataclass(frozen=True)
class UserRecord:
    user_id: str
    department: str
    role_title: str
    direct_groups: tuple[str, ...]
    direct_entitlements: tuple[str, ...]
    revoked_groups: tuple[str, ...] = ()
    expected_hidden_sod: bool = False


@dataclass(frozen=True)
class GraphDataset:
    users: tuple[UserRecord, ...]
    group_entitlements: dict[str, tuple[str, ...]]
    edges: tuple[GroupEdge, ...]


@dataclass(frozen=True)
class EffectiveGrant:
    entitlement: str
    path: tuple[str, ...]
    hop_depth: int
    via_service_account: bool


@dataclass(frozen=True)
class SoDFinding:
    user_id: str
    department: str
    pair_id: str
    framework_ref: str
    left_entitlement: str
    right_entitlement: str
    left_path: tuple[str, ...]
    right_path: tuple[str, ...]
    max_hop_depth: int
    via_service_account: bool
    severity: str
    risk_weight: int


@dataclass(frozen=True)
class UserAuditResult:
    user_id: str
    department: str
    role_title: str
    direct_entitlement_count: int
    effective_entitlement_count: int
    flat_uar_pass: bool
    transitive_sod_pass: bool
    max_chain_depth: int
    revoked_edges_skipped: int
    risk_score: int
    findings: tuple[SoDFinding, ...] = field(default_factory=tuple)


@dataclass(frozen=True)
class DepartmentStats:
    department: str
    total_users: int
    flat_uar_passes: int
    transitive_passes: int
    hidden_sod_users: int
    hidden_sod_rate_pct: float


@dataclass(frozen=True)
class AuditSummary:
    total_users: int
    flat_uar_passes: int
    transitive_passes: int
    hidden_sod_users: int
    hidden_sod_rate_pct: float
    total_findings: int
    multi_conflict_users: int
    delegation_chain_findings: int
    revoked_edges_skipped: int
    departments: tuple[DepartmentStats, ...]
    results: tuple[UserAuditResult, ...]
