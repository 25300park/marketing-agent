# -*- coding: utf-8 -*-
from __future__ import annotations

import hashlib
import json
from copy import deepcopy

from src.foundations.phase8_1_final_gate_contracts import (
    FINAL_GATE_VERSION,
    REQUIRED_TASKS,
)
from phase8_1_final_gate_store import (
    Phase8FinalGateStore,
)


class Phase8FinalGateService:
    def __init__(self, store=None):
        self.store = store or Phase8FinalGateStore()

    def default_evidence(self):
        return {
            "version": FINAL_GATE_VERSION,
            "task_results": {
                task: True
                for task in REQUIRED_TASKS
            },
            "phase7_regression": True,
            "phase7_source_immutable": True,
            "api_read_only": True,
            "authority_safe": True,
            "data_safety_safe": True,
            "deterministic": True,
            "freshness_state": "FRESH",
            "lineage_state": "VALID",
        }

    def _fingerprint(self, evidence):
        canonical = json.dumps(
            evidence,
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=False,
        )

        return hashlib.sha256(
            canonical.encode("utf-8")
        ).hexdigest()

    def evaluate(self, evidence):
        data = deepcopy(evidence)

        fingerprint = self._fingerprint(data)

        # BLOCKED
        if (
            data.get("authority_safe") is not True
            or data.get("data_safety_safe") is not True
            or data.get("phase7_regression") is not True
            or data.get("phase7_source_immutable") is not True
        ):
            decision = "BLOCKED"

        # STALE
        elif data.get("freshness_state") == "EXPIRED":
            decision = "STALE"

        # UNKNOWN
        elif data.get("lineage_state") in (
            "UNKNOWN",
            "BROKEN",
            "MISSING",
            "MISMATCH",
        ):
            decision = "UNKNOWN"

        # INCOMPLETE
        elif not all(
            data.get("task_results", {}).get(task) is True
            for task in REQUIRED_TASKS
        ):
            decision = "INCOMPLETE"

        else:
            decision = "READY"

        return {
            "final_gate_id": fingerprint,
            "version": FINAL_GATE_VERSION,
            "decision": decision,
            "evidence_fingerprint": fingerprint,
            "task_results": deepcopy(
                data.get("task_results", {})
            ),
            "immutable": True,
        }

    def completion_evidence(self, evidence):
        result = self.evaluate(evidence)

        return {
            "completion_ready": result["decision"] == "READY",
            "decision": result["decision"],
            "task_count": len(REQUIRED_TASKS),
            "evidence_fingerprint": result[
                "evidence_fingerprint"
            ],
        }
