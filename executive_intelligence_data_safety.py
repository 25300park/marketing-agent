# -*- coding: utf-8 -*-
from __future__ import annotations


SAFETY_STATES = (
    "SAFE",
    "BLOCKED",
    "UNKNOWN",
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

    # Sensitive attributes
    "race",
    "ethnicity",
    "religion",
    "health",
    "medical_condition",
    "political_affiliation",
    "sexual_orientation",
    "sex_life",
    "criminal_history",
    "trade_union",
    "passport",
    "national_id",
    "identity_document",
}


def _normalized_key(value):
    return str(value or "").strip().lower()


def _find_forbidden_field(value):
    if isinstance(value, dict):
        for key, child in value.items():
            normalized = _normalized_key(key)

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


def evaluate_data_safety(payload):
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

    forbidden = _find_forbidden_field(payload)

    if forbidden is not None:
        return {
            "safety_status": "BLOCKED",
            "reason": f"FORBIDDEN_FIELD_{forbidden.upper()}",
        }

    return {
        "safety_status": "SAFE",
        "reason": "AGGREGATED_DATA_SAFE",
    }
