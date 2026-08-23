# -*- coding: utf-8 -*-
from __future__ import annotations

from copy import deepcopy


SAFETY_VERSION = "EXECUTIVE_KPI_SAFETY/v1"

SAFETY_STATES = (
    "SAFE",
    "BLOCKED",
    "UNKNOWN",
)

AUTHORITY_STATES = (
    "VALID",
    "RESTRICTED",
    "BLOCKED",
    "UNKNOWN",
)

ALLOWED_AUTHORITIES = (
    "READ_PHASE7_EVIDENCE",
    "READ_EXECUTIVE_KPI",
    "AGGREGATE_METRICS",
    "CALCULATE_KPI",
    "CREATE_IMMUTABLE_KPI_SNAPSHOT",
    "READ_KPI_SNAPSHOT",
)

FORBIDDEN_AUTHORITIES = (
    "EXECUTE_OPTIMIZATION",
    "APPROVE_EXECUTION",
    "ACTIVATE_PRODUCTION",
    "PUBLISH_CONTENT",
    "CHANGE_BUDGET",
    "CHANGE_PROVIDER",
    "OVERRIDE_CEO_AUTHORITY",
    "MODIFY_PHASE7_DATA",
    "DELETE_KPI_SNAPSHOT",
    "UPDATE_KPI_SNAPSHOT",
)

FORBIDDEN_FIELDS = {
    # PII
    "name",
    "email",
    "phone",
    "customer_identity",
    "owner_identity",
    "exact_address",
    "message",
    "message_body",
    "passport",
    "national_id",
    "identity_document",

    # Secrets
    "api_key",
    "access_token",
    "refresh_token",
    "oauth_token",
    "password",
    "credential",
    "credentials",
    "client_secret",
    "private_key",
    "provider_secret",

    # Sensitive data
    "race",
    "ethnicity",
    "religion",
    "health_condition",
    "medical_condition",
    "political_affiliation",
    "sexual_orientation",
    "criminal_history",
    "trade_union",
}


def _normalize_key(value):
    return str(value or "").strip().lower()


def _find_forbidden_field(value):
    if isinstance(value, dict):
        for key, child in value.items():
            normalized = _normalize_key(key)

            if normalized in FORBIDDEN_FIELDS:
                return normalized

            nested = _find_forbidden_field(child)

            if nested is not None:
                return nested

        return None

    if isinstance(value, (list, tuple)):
        for item in value:
            nested = _find_forbidden_field(item)

            if nested is not None:
                return nested

        return None

    return None


def evaluate_kpi_payload_safety(payload):
    if payload is None:
        return {
            "safety_status": "UNKNOWN",
            "reason": "PAYLOAD_MISSING",
        }

    if isinstance(payload, dict) and not payload:
        return {
            "safety_status": "UNKNOWN",
            "reason": "PAYLOAD_EMPTY",
        }

    forbidden = _find_forbidden_field(
        deepcopy(payload)
    )

    if forbidden is not None:
        return {
            "safety_status": "BLOCKED",
            "reason": f"FORBIDDEN_FIELD_{forbidden.upper()}",
        }

    return {
        "safety_status": "SAFE",
        "reason": "AGGREGATED_KPI_SAFE",
    }


def evaluate_kpi_authority(
    *,
    authorities,
    phase7_authority_inherited,
    phase6_authority_inherited,
):
    if authorities is None:
        return {
            "authority_status": "UNKNOWN",
            "reason": "AUTHORITY_DECLARATION_MISSING",
        }

    normalized = tuple(
        str(value or "").strip().upper()
        for value in deepcopy(authorities)
    )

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

    for forbidden in FORBIDDEN_AUTHORITIES:
        if forbidden in normalized:
            return {
                "authority_status": "BLOCKED",
                "reason": f"FORBIDDEN_AUTHORITY_{forbidden}",
            }

    required = set(ALLOWED_AUTHORITIES)
    actual = set(normalized)

    if required.issubset(actual):
        return {
            "authority_status": "VALID",
            "reason": "KPI_READ_AGGREGATE_SCOPE_VALID",
        }

    return {
        "authority_status": "RESTRICTED",
        "reason": "KPI_AUTHORITY_SCOPE_INCOMPLETE",
    }
