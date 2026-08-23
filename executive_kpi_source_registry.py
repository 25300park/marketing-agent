# -*- coding: utf-8 -*-
from __future__ import annotations

from copy import deepcopy


SOURCE_PRIORITIES = (
    "PRIMARY",
    "SECONDARY",
    "SUPPORTING",
)

ALLOWED_SOURCE_PHASES = (
    "7-1",
    "7-2",
    "7-3",
    "7-4",
    "7-5",
    "7-6",
    "7-7",
    "7-8",
    "7-9",
    "7-10",
    "7-11",
    "7-12",
    "DERIVED",
)

ALLOWED_AGGREGATION_TYPES = (
    "SUM",
    "COUNT",
    "AVERAGE",
    "LATEST",
    "RATIO",
    "DERIVED",
)


def _normalize(value):
    return str(value or "").strip().upper()


class ExecutiveKPISourceRegistry:
    def __init__(self):
        self._bindings = {}

    def register(self, binding):
        data = deepcopy(binding)

        kpi_id = str(
            data.get("kpi_id") or ""
        ).strip()

        if not kpi_id:
            raise ValueError("SOURCE_KPI_ID_REQUIRED")

        source_phase = _normalize(
            data.get("source_phase")
        )

        if source_phase not in ALLOWED_SOURCE_PHASES:
            raise ValueError("SOURCE_PHASE_INVALID")

        priority = _normalize(
            data.get("priority")
        )

        if priority not in SOURCE_PRIORITIES:
            raise ValueError("SOURCE_PRIORITY_INVALID")

        aggregation_type = _normalize(
            data.get("aggregation_type")
        )

        if aggregation_type not in ALLOWED_AGGREGATION_TYPES:
            raise ValueError(
                "SOURCE_AGGREGATION_TYPE_INVALID"
            )

        normalized = {
            "kpi_id": kpi_id,
            "source_phase": source_phase,
            "source_domain": _normalize(
                data.get("source_domain")
            ),
            "source_metric": str(
                data.get("source_metric") or ""
            ).strip(),
            "required": data.get("required") is True,
            "priority": priority,
            "aggregation_type": aggregation_type,
        }

        existing = self._bindings.setdefault(
            kpi_id,
            [],
        )

        if priority == "PRIMARY":
            if any(
                item["priority"] == "PRIMARY"
                for item in existing
            ):
                raise ValueError(
                    "SOURCE_REGISTRY_PRIMARY_CONFLICT"
                )

        existing.append(
            deepcopy(normalized)
        )

        return deepcopy(normalized)

    def get(self, kpi_id):
        values = self._bindings.get(
            str(kpi_id),
            [],
        )

        return [
            deepcopy(item)
            for item in values
        ]

    def primary(self, kpi_id):
        for item in self.get(kpi_id):
            if item["priority"] == "PRIMARY":
                return deepcopy(item)

        return None
