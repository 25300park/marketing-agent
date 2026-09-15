# -*- coding: utf-8 -*-
"""Shared LIVE publishing safety contracts for Phase 3-FINAL-A."""

EXECUTION_MODE_LIVE = "LIVE"
PROVIDER_ACTIVATION_STATES = frozenset({"DISABLED", "CANARY", "PRODUCTION"})
LIVE_FAILURE_CLASSES = frozenset({
    "AUTH_FAILURE",
    "RATE_LIMITED",
    "PROVIDER_REJECTED",
    "AMBIGUOUS_NETWORK",
})
LIVE_CONFIRM_STATUSES = frozenset({"ACTIVE", "CONSUMED", "EXPIRED", "REVOKED"})
LIVE_DELIVERY_STATES = frozenset({"LIVE_CONFIRMED", "LIVE_FAILED", "UNKNOWN_DELIVERY"})


def normalize_execution_mode(value):
    mode = str(value or "").strip().upper()
    if mode not in {"NO_NETWORK", EXECUTION_MODE_LIVE}:
        raise ValueError("EXECUTION_MODE_INVALID")
    return mode


def normalize_activation_state(value):
    state = str(value or "").strip().upper()
    if state not in PROVIDER_ACTIVATION_STATES:
        raise ValueError("LIVE_PROVIDER_ACTIVATION_INVALID")
    return state


def normalize_failure_class(value, allow_blank=True):
    text = str(value or "").strip().upper()
    if not text and allow_blank:
        return ""
    if text not in LIVE_FAILURE_CLASSES:
        raise ValueError("LIVE_FAILURE_CLASS_INVALID")
    return text
