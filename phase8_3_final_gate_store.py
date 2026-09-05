# -*- coding: utf-8 -*-
"""Append-only in-memory final gate evidence store."""

from copy import deepcopy

_STORE = {}


def save_final_gate_evidence(evidence):
    item = deepcopy(dict(evidence))
    evidence_id = str(item.get("evidence_id") or "")
    if not evidence_id:
        raise ValueError("final_gate_evidence_id_required")

    existing = _STORE.get(evidence_id)
    if existing is not None:
        if existing != item:
            raise ValueError("final_gate_evidence_conflict")
        return deepcopy(existing)

    _STORE[evidence_id] = deepcopy(item)
    return deepcopy(item)


def get_final_gate_evidence(evidence_id):
    item = _STORE.get(str(evidence_id))
    return deepcopy(item) if item is not None else None


def list_final_gate_evidence():
    return [deepcopy(_STORE[k]) for k in sorted(_STORE)]


def clear_final_gate_evidence_for_test():
    _STORE.clear()
