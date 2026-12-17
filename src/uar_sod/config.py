"""Policy loader and schema validator for configs/policy.json."""
from __future__ import annotations

from dataclasses import dataclass
import json
from pathlib import Path

from uar_sod.models import ToxicPair


class PolicyConfigError(ValueError):
    """Raised when policy JSON is missing, malformed, or out of bounds."""


@dataclass(frozen=True)
class PolicyConfig:
    max_depth: int
    strict_mode: bool
    max_transitive_sod_rate_pct: float
    ignore_revoked_edges: bool
    minutes_per_flagged_user: float
    toxic_pairs: tuple[ToxicPair, ...]


def load_policy(path: Path) -> PolicyConfig:
    if not path.exists():
        raise PolicyConfigError(f"Policy file not found: {path}")
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise PolicyConfigError(f"Invalid policy JSON: {exc}") from exc
    if not isinstance(raw, dict):
        raise PolicyConfigError("Policy root must be a JSON object")

    required = (
        "max_depth",
        "strict_mode",
        "max_transitive_sod_rate_pct",
        "ignore_revoked_edges",
        "minutes_per_flagged_user",
        "toxic_pairs",
    )
    for key in required:
        if key not in raw:
            raise PolicyConfigError(f"Missing required policy key: {key}")

    max_depth = raw["max_depth"]
    if not isinstance(max_depth, int) or max_depth < 1 or max_depth > 16:
        raise PolicyConfigError("max_depth must be an integer between 1 and 16")

    strict_mode = raw["strict_mode"]
    if not isinstance(strict_mode, bool):
        raise PolicyConfigError("strict_mode must be a boolean")

    ignore_revoked = raw["ignore_revoked_edges"]
    if not isinstance(ignore_revoked, bool):
        raise PolicyConfigError("ignore_revoked_edges must be a boolean")

    max_rate = float(raw["max_transitive_sod_rate_pct"])
    if max_rate < 0.0 or max_rate > 100.0:
        raise PolicyConfigError("max_transitive_sod_rate_pct must be within [0, 100]")

    mins = float(raw["minutes_per_flagged_user"])
    if mins <= 0.0:
        raise PolicyConfigError("minutes_per_flagged_user must be positive")

    raw_pairs = raw["toxic_pairs"]
    if not isinstance(raw_pairs, list) or not raw_pairs:
        raise PolicyConfigError("toxic_pairs must be a non-empty list")

    pairs: list[ToxicPair] = []
    for item in raw_pairs:
        if not isinstance(item, dict):
            raise PolicyConfigError("Each toxic pair must be an object")
        for field_name in (
            "pair_id",
            "framework_ref",
            "left_entitlement",
            "right_entitlement",
            "severity",
            "risk_weight",
        ):
            if field_name not in item:
                raise PolicyConfigError(f"Toxic pair missing key: {field_name}")
        pairs.append(
            ToxicPair(
                pair_id=str(item["pair_id"]),
                framework_ref=str(item["framework_ref"]),
                left_entitlement=str(item["left_entitlement"]),
                right_entitlement=str(item["right_entitlement"]),
                severity=str(item["severity"]),
                risk_weight=int(item["risk_weight"]),
            )
        )

    return PolicyConfig(
        max_depth=max_depth,
        strict_mode=strict_mode,
        max_transitive_sod_rate_pct=max_rate,
        ignore_revoked_edges=ignore_revoked,
        minutes_per_flagged_user=mins,
        toxic_pairs=tuple(pairs),
    )
