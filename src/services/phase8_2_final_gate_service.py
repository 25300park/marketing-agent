# -*- coding: utf-8 -*-
from __future__ import annotations

import hashlib
import json
from copy import deepcopy

from src.foundations.phase8_2_final_gate_contracts import (
    TASK_COVERAGE,
)


_REQUIRED_GATES = (
    "phase8_1_regression_pass",
    "phase7_regression_pass",
    "phase7_source_immutability_pass",
    "read_only_api_pass",
    "snapshot_immutability_pass",
    "zero_new_execution_authority_pass",
    "pii_secret_safety_pass",
    "determinism_idempotency_pass",
)


def _completion_id(evidence):
    payload = json.dumps(
        evidence,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
    )

    return hashlib.sha256(
        payload.encode("utf-8")
    ).hexdigest()


def evaluate_phase8_2_completion(
    evidence,
):
    source = deepcopy(
        evidence or {}
    )

    task_gates = deepcopy(
        source.get("task_gates") or {}
    )

    task_values = [
        task_gates.get(task_no)
        for task_no in TASK_COVERAGE
    ]

    gate_values = [
        source.get(name)
        for name in _REQUIRED_GATES
    ]

    all_values = (
        task_values
        + gate_values
    )

    # ---------------------------------------------------------
    # BLOCKED
    # ---------------------------------------------------------

    if any(
        value is False
        for value in all_values
    ):
        state = "BLOCKED"

    # ---------------------------------------------------------
    # UNKNOWN
    # ---------------------------------------------------------

    elif any(
        value is None
        for value in all_values
    ):
        state = "UNKNOWN"

    # ---------------------------------------------------------
    # INCOMPLETE
    # ---------------------------------------------------------

    elif source.get(
        "completion_evidence_present"
    ) is not True:
        state = "INCOMPLETE"

    # ---------------------------------------------------------
    # READY
    # ---------------------------------------------------------

    else:
        state = "READY"

    completion_ready = (
        state == "READY"
    )

    completion_evidence = {
        "task_gates": deepcopy(
            task_gates
        ),
        "phase8_1_regression_pass": source.get(
            "phase8_1_regression_pass"
        ),
        "phase7_regression_pass": source.get(
            "phase7_regression_pass"
        ),
        "phase7_source_immutability_pass": source.get(
            "phase7_source_immutability_pass"
        ),
        "read_only_api_pass": source.get(
            "read_only_api_pass"
        ),
        "snapshot_immutability_pass": source.get(
            "snapshot_immutability_pass"
        ),
        "zero_new_execution_authority_pass": source.get(
            "zero_new_execution_authority_pass"
        ),
        "pii_secret_safety_pass": source.get(
            "pii_secret_safety_pass"
        ),
        "determinism_idempotency_pass": source.get(
            "determinism_idempotency_pass"
        ),
        "completion_evidence_present": source.get(
            "completion_evidence_present"
        ),
    }

    result = {
        "completion_state": state,
        "completion_ready": completion_ready,
        "completion_evidence": completion_evidence,
    }

    result["completion_id"] = _completion_id(
        result
    )

    return result
