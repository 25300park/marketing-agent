# -*- coding: utf-8 -*-
from __future__ import annotations

from copy import deepcopy


FINAL_GATE_API_VERSION = "PHASE8_2_FINAL_GATE_API/v1"

FINAL_GATE_API_ROUTES = (
    (
        "GET",
        "/api/executive/phase8-2/completion",
    ),
    (
        "GET",
        "/api/executive/phase8-2/completion/evidence",
    ),
)


class Phase82FinalGateAPI:
    def __init__(self, store):
        self._store = store

    def _latest(self):
        records = self._store.list()

        if not records:
            return None

        return records[-1]

    def get_completion(self):
        record = self._latest()

        if record is None:
            return {
                "ok": False,
                "error": {
                    "code": "PHASE8_2_COMPLETION_NOT_FOUND",
                },
            }

        return {
            "ok": True,
            "data": deepcopy(record),
        }

    def get_completion_evidence(self):
        record = self._latest()

        if record is None:
            return {
                "ok": False,
                "error": {
                    "code": "PHASE8_2_COMPLETION_NOT_FOUND",
                },
            }

        return {
            "ok": True,
            "data": deepcopy(
                record.get(
                    "completion_evidence"
                )
            ),
        }
