# -*- coding: utf-8 -*-
from __future__ import annotations

from copy import deepcopy


PHASE7_SOURCE_MAP = {
    "7-1": {
        "domain": "LIVE_OUTCOME",
        "read_methods": ("snapshots",),
    },
    "7-2": {
        "domain": "ATTRIBUTION",
        "read_methods": ("attributions",),
    },
    "7-3": {
        "domain": "EXPERIMENT",
        "read_methods": ("experiments", "results"),
    },
    "7-4": {
        "domain": "LEARNING_MEMORY",
        "read_methods": ("learning_records", "evidence"),
    },
    "7-5": {
        "domain": "CROSS_CHANNEL_INTELLIGENCE",
        "read_methods": ("intelligence", "evidence"),
    },
    "7-6": {
        "domain": "CONTENT_PERFORMANCE_LEARNING",
        "read_methods": ("performances", "learnings", "evidence"),
    },
    "7-7": {
        "domain": "AUDIENCE_LEAD_QUALITY",
        "read_methods": ("quality_records", "learnings", "evidence"),
    },
    "7-8": {
        "domain": "BUDGET_RESOURCE_OPTIMIZATION",
        "read_methods": (
            "efficiencies",
            "resources",
            "opportunities",
            "evidence",
        ),
    },
    "7-9": {
        "domain": "OPTIMIZATION_PROPOSAL",
        "read_methods": ("proposals", "evidence", "handoffs"),
    },
    "7-10": {
        "domain": "CONTROLLED_OPTIMIZATION_EXECUTION",
        "read_methods": ("executions", "history"),
    },
    "7-11": {
        "domain": "CONTINUOUS_LEARNING_E2E",
        "read_methods": ("runs", "events"),
    },
    "7-12": {
        "domain": "FINAL_LEARNING_OPTIMIZATION_GATE",
        "read_methods": ("all_runs",),
    },
}


class Phase7ReadAdapter:
    def __init__(self, stores=None):
        self._stores = dict(stores or {})

    def read_phase(self, phase):
        phase_key = str(phase or "").strip()

        source = PHASE7_SOURCE_MAP.get(phase_key)

        if source is None:
            return {
                "phase": phase_key,
                "domain": None,
                "status": "UNKNOWN",
                "data": None,
            }

        store = self._stores.get(phase_key)

        if store is None:
            return {
                "phase": phase_key,
                "domain": source["domain"],
                "status": "UNKNOWN",
                "data": None,
            }

        data = {}

        for method_name in source["read_methods"]:
            reader = getattr(store, method_name, None)

            if reader is None or not callable(reader):
                return {
                    "phase": phase_key,
                    "domain": source["domain"],
                    "status": "UNKNOWN",
                    "data": None,
                }

            try:
                value = reader()
            except Exception:
                return {
                    "phase": phase_key,
                    "domain": source["domain"],
                    "status": "UNKNOWN",
                    "data": None,
                }

            data[method_name] = deepcopy(value)

        return {
            "phase": phase_key,
            "domain": source["domain"],
            "status": "AVAILABLE",
            "data": deepcopy(data),
        }

    def read_all(self):
        return {
            phase: self.read_phase(phase)
            for phase in PHASE7_SOURCE_MAP
        }
