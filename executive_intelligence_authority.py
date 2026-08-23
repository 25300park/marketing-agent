# -*- coding: utf-8 -*-
from __future__ import annotations


ALLOWED_READ_AUTHORITIES = (
    "READ_EXECUTIVE_METRICS",
    "READ_KPI_SNAPSHOTS",
    "READ_BUSINESS_HEALTH",
    "READ_EVIDENCE",
    "READ_FRESHNESS",
    "READ_READINESS",
)

FORBIDDEN_AUTHORITIES = (
    "EXECUTE_OPTIMIZATION",
    "APPROVE_EXECUTION",
    "ACTIVATE_PRODUCTION",
    "PUBLISH_CONTENT",
    "CHANGE_BUDGET",
    "CHANGE_PROVIDER",
    "OVERRIDE_CEO_AUTHORITY",
)

AUTHORITY_STATES = (
    "VALID",
    "RESTRICTED",
    "BLOCKED",
    "UNKNOWN",
)


def evaluate_authority(
    *,
    authorities,
    phase7_authority_inherited,
    phase6_authority_inherited,
    historical_approval_reused,
):
    if authorities is None:
        return {
            "authority_status": "UNKNOWN",
            "reason": "AUTHORITY_DECLARATION_MISSING",
        }

    normalized = tuple(
        str(value or "").strip().upper()
        for value in authorities
    )

    # ---------------------------------------------------------
    # Forbidden inheritance / reuse
    # ---------------------------------------------------------

    if phase7_authority_inherited is True:
        return {
            "authority_status": "BLOCKED",
            "reason": "PHASE7_AUTHORITY_INHERITANCE_FORBIDDEN",
        }

    if phase6_authority_inherited is True:
        return {
            "authority_status": "BLOCKED",
            "reason": "PHASE6_AUTHORITY_INHERITANCE_FORBIDDEN",
        }

    if historical_approval_reused is True:
        return {
            "authority_status": "BLOCKED",
            "reason": "HISTORICAL_APPROVAL_REUSE_FORBIDDEN",
        }

    # ---------------------------------------------------------
    # Forbidden authorities
    # ---------------------------------------------------------

    for forbidden in FORBIDDEN_AUTHORITIES:
        if forbidden in normalized:
            return {
                "authority_status": "BLOCKED",
                "reason": f"FORBIDDEN_AUTHORITY_{forbidden}",
            }

    # ---------------------------------------------------------
    # Required read-only scope
    # ---------------------------------------------------------

    required = set(ALLOWED_READ_AUTHORITIES)
    actual = set(normalized)

    if required.issubset(actual):
        return {
            "authority_status": "VALID",
            "reason": "READ_ONLY_SCOPE_VALID",
        }

    return {
        "authority_status": "RESTRICTED",
        "reason": "REQUIRED_READ_SCOPE_INCOMPLETE",
    }
