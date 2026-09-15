# -*- coding: utf-8 -*-
"""Phase 8-3 explanatory relationship analysis.

This module does not infer causality unless explicit causal evidence is supplied.
"""

from src.foundations.executive_decision_contracts import RELATIONSHIP_TYPES


_POSITIVE = {"POSITIVE", "IMPROVING"}
_NEGATIVE = {"NEGATIVE", "DECLINING"}
_UNKNOWN = {"UNKNOWN", "INCOMPLETE"}


def classify_relationship(left, right, *, causal_evidence=False):
    left = dict(left or {})
    right = dict(right or {})

    left_state = str(left.get("state") or "UNKNOWN").upper()
    right_state = str(right.get("state") or "UNKNOWN").upper()

    if (
        left.get("depends_on")
        and right.get("evidence_id")
        and left.get("depends_on") == right.get("evidence_id")
    ):
        relationship = "DEPENDENT"
    elif left_state in _UNKNOWN or right_state in _UNKNOWN:
        relationship = "UNKNOWN"
    elif (
        left_state in _POSITIVE and right_state in _POSITIVE
    ):
        relationship = "SUPPORTS"
    elif (
        left_state in _POSITIVE and right_state in _NEGATIVE
    ) or (
        left_state in _NEGATIVE and right_state in _POSITIVE
    ):
        relationship = "CONTRADICTS"
    elif (
        left_state in _NEGATIVE and right_state in _NEGATIVE
    ):
        relationship = "CORRELATED"
    else:
        relationship = "UNKNOWN"

    if relationship not in RELATIONSHIP_TYPES:
        raise AssertionError("relationship_contract_violation")

    return {
        "relationship": relationship,
        "left_state": left_state,
        "right_state": right_state,
        "causal_claim": bool(causal_evidence),
        "scope_match": left.get("scope_id") == right.get("scope_id"),
    }
