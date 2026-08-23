# -*- coding: utf-8 -*-
from __future__ import annotations

from copy import deepcopy


class Phase8FinalGateStore:
    def __init__(self):
        self._records = {}

    def save(self, record):
        final_gate_id = str(
            record.get("final_gate_id") or ""
        ).strip()

        if not final_gate_id:
            raise ValueError("FINAL_GATE_ID_REQUIRED")

        self._records[final_gate_id] = deepcopy(record)

        return deepcopy(
            self._records[final_gate_id]
        )

    def get(self, final_gate_id):
        record = self._records.get(
            str(final_gate_id)
        )

        return deepcopy(record) if record is not None else None

    def all(self):
        return [
            deepcopy(record)
            for record in self._records.values()
        ]
