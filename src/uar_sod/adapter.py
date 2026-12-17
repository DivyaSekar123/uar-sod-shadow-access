"""Offline wire adapter validating UAR identity graphs and entitlement JSON payloads."""
from __future__ import annotations

import json
from pathlib import Path

from uar_sod.models import GraphDataset, GroupEdge, UserRecord


class InputContractError(ValueError):
    """Raised when the UAR graph file violates the expected wire contract (CLI exit 2)."""


VALID_EDGE_TYPES = {"group_nesting", "service_delegation"}


def load_graph_dataset(path: Path) -> GraphDataset:
    if not path.exists():
        raise InputContractError(f"UAR graph file not found: {path}")
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise InputContractError(f"Malformed JSON in {path}: {exc}") from exc
    if not isinstance(raw, dict):
        raise InputContractError("Dataset root must be a JSON object")

    for req_key in ("users", "group_entitlements", "edges"):
        if req_key not in raw:
            raise InputContractError(f"Missing required dataset key: {req_key}")

    raw_ge = raw["group_entitlements"]
    if not isinstance(raw_ge, dict):
        raise InputContractError("group_entitlements must be a JSON object")
    group_entitlements: dict[str, tuple[str, ...]] = {}
    for grp, ents in raw_ge.items():
        if not isinstance(ents, list) or not all(isinstance(e, str) for e in ents):
            raise InputContractError(f"Invalid entitlement list for group: {grp}")
        group_entitlements[str(grp)] = tuple(ents)

    raw_edges = raw["edges"]
    if not isinstance(raw_edges, list):
        raise InputContractError("edges must be a JSON list")
    edges: list[GroupEdge] = []
    for idx, edge in enumerate(raw_edges):
        if not isinstance(edge, dict):
            raise InputContractError(f"Edge at index {idx} must be an object")
        for ek in ("source", "target", "edge_type", "active"):
            if ek not in edge:
                raise InputContractError(f"Edge {idx} missing required key: {ek}")
        etype = str(edge["edge_type"])
        if etype not in VALID_EDGE_TYPES:
            raise InputContractError(f"Unsupported edge_type '{etype}' at index {idx}")
        if not isinstance(edge["active"], bool):
            raise InputContractError(f"Edge {idx} field 'active' must be boolean")
        edges.append(
            GroupEdge(
                source=str(edge["source"]),
                target=str(edge["target"]),
                edge_type=etype,
                active=edge["active"],
            )
        )

    raw_users = raw["users"]
    if not isinstance(raw_users, list) or not raw_users:
        raise InputContractError("users must be a non-empty JSON list")
    users: list[UserRecord] = []
    seen_ids: set[str] = set()
    for idx, usr in enumerate(raw_users):
        if not isinstance(usr, dict):
            raise InputContractError(f"User at index {idx} must be an object")
        for uk in ("user_id", "department", "role_title", "direct_groups", "direct_entitlements"):
            if uk not in usr:
                raise InputContractError(f"User {idx} missing required key: {uk}")
        uid = str(usr["user_id"])
        if uid in seen_ids:
            raise InputContractError(f"Duplicate user_id detected: {uid}")
        seen_ids.add(uid)
        if not isinstance(usr["direct_groups"], list):
            raise InputContractError(f"User {uid} direct_groups must be a list")
        if not isinstance(usr["direct_entitlements"], list):
            raise InputContractError(f"User {uid} direct_entitlements must be a list")
        users.append(
            UserRecord(
                user_id=uid,
                department=str(usr["department"]),
                role_title=str(usr["role_title"]),
                direct_groups=tuple(str(g) for g in usr["direct_groups"]),
                direct_entitlements=tuple(str(e) for e in usr["direct_entitlements"]),
                revoked_groups=tuple(str(g) for g in usr.get("revoked_groups", [])),
                expected_hidden_sod=bool(usr.get("expected_hidden_sod", False)),
            )
        )

    return GraphDataset(
        users=tuple(users),
        group_entitlements=group_entitlements,
        edges=tuple(edges),
    )
