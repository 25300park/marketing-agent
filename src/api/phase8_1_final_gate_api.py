# -*- coding: utf-8 -*-
from __future__ import annotations

from copy import deepcopy


class Phase8FinalGateAPI:
    def __init__(self, service):
        self._service = service

    def get_final_gate(self):
        evidence = self._service.default_evidence()
        result = self._service.evaluate(evidence)

        return {
            "ok": True,
            "data": deepcopy(result),
        }
