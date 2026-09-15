# -*- coding: utf-8 -*-
from __future__ import annotations

from copy import deepcopy


KPI_API_VERSION = "EXECUTIVE_KPI_API/v1"

KPI_API_ROUTES = (
    ("GET", "/api/executive/kpis"),
    ("GET", "/api/executive/kpis/<kpi_id>"),
    ("GET", "/api/executive/kpis/summary"),
    ("GET", "/api/executive/kpis/dimensions"),
    ("GET", "/api/executive/kpis/health"),
    ("GET", "/api/executive/kpis/freshness"),
)


class ExecutiveKPIAPI:
    def __init__(self, read_model):
        self._read_model = read_model

    def _ok(self, data):
        return {
            "ok": True,
            "data": deepcopy(data),
        }

    def _error(self, code):
        return {
            "ok": False,
            "error": {
                "code": str(code),
            },
        }

    def get_kpis(self, filters=None):
        return self._ok(
            self._read_model.read(
                filters=deepcopy(filters or {})
            )
        )

    def get_kpi(self, kpi_id):
        values = self._read_model.read(
            filters={
                "kpi_id": str(kpi_id),
            }
        )

        if not values:
            return self._error(
                "EXECUTIVE_KPI_NOT_FOUND"
            )

        return self._ok(values[0])

    def get_summary(self):
        return self._ok(
            self._read_model.summary()
        )

    def get_dimensions(self):
        values = self._read_model.read()

        dimensions = sorted(
            {
                str(
                    item.get("dimension") or ""
                ).strip()
                for item in values
                if str(
                    item.get("dimension") or ""
                ).strip()
            }
        )

        return self._ok(dimensions)

    def get_health(self):
        values = self._read_model.read()

        counts = {
            "HEALTHY": 0,
            "WATCH": 0,
            "WARNING": 0,
            "CRITICAL": 0,
            "UNKNOWN": 0,
        }

        for item in values:
            state = str(
                item.get("health_state") or "UNKNOWN"
            ).strip().upper()

            if state not in counts:
                state = "UNKNOWN"

            counts[state] += 1

        return self._ok(counts)

    def get_freshness(self):
        values = self._read_model.read()

        counts = {
            "FRESH": 0,
            "STALE": 0,
            "EXPIRED": 0,
            "UNKNOWN": 0,
        }

        for item in values:
            state = str(
                item.get("freshness") or "UNKNOWN"
            ).strip().upper()

            if state not in counts:
                state = "UNKNOWN"

            counts[state] += 1

        return self._ok(counts)
