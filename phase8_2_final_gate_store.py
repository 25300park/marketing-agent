# -*- coding: utf-8 -*-
from __future__ import annotations

from copy import deepcopy


class Phase82FinalGateStore:
    def __init__(self):
        self._records = {}

    def save(self, record):
        data = deepcopy(record)

        completion_id = str(
            data.get("completion_id") or ""
        ).strip()

        if not completion_id:
            raise ValueError(
                "PHASE8_2_COMPLETION_ID_REQUIRED"
            )

        existing = self._records.get(
            completion_id
        )

        if existing is not None:
            if existing != data:
                raise ValueError(
                    "PHASE8_2_COMPLETION_MUTATION_CONFLICT"
                )

            return deepcopy(existing)

        self._records[completion_id] = deepcopy(
            data
        )

        return deepcopy(
            self._records[completion_id]
        )

    def get(self, completion_id):
        record = self._records.get(
            str(completion_id)
        )

        return (
            deepcopy(record)
            if record is not None
            else None
        )

    def list(self):
        return [
            deepcopy(record)
            for _, record in sorted(
                self._records.items()
            )
        ]
