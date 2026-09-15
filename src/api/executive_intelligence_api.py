# -*- coding: utf-8 -*-
from __future__ import annotations

from copy import deepcopy


EXECUTIVE_API_VERSION = "EXECUTIVE_INTELLIGENCE_API/v1"

EXECUTIVE_API_ROUTES = (
    ("GET", "/api/executive/metrics"),
    ("GET", "/api/executive/kpi-snapshots"),
    ("GET", "/api/executive/health"),
    ("GET", "/api/executive/evidence/<id>"),
    ("GET", "/api/executive/readiness"),
)


class ExecutiveIntelligenceAPI:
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

    def get_metrics(self):
        return self._ok(
            self._read_model.read_metrics()
        )

    def get_kpi_snapshots(self):
        return self._ok(
            self._read_model.read_snapshots()
        )

    def get_health(self):
        return self._ok(
            self._read_model.read_health()
        )

    def get_evidence(self, evidence_id):
        evidence = self._read_model.read_evidence(
            evidence_id
        )

        if evidence is None:
            return self._error(
                "EXECUTIVE_EVIDENCE_NOT_FOUND"
            )

        return self._ok(evidence)

    def get_readiness(self):
        return self._ok(
            self._read_model.read_readiness()
        )
