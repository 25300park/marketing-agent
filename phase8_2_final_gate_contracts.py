# -*- coding: utf-8 -*-
from __future__ import annotations


PHASE8_2_FINAL_GATE_VERSION = "PHASE8_2_FINAL_GATE/v1"

COMPLETION_STATES = (
    "READY",
    "BLOCKED",
    "UNKNOWN",
    "INCOMPLETE",
)

TASK_COVERAGE = tuple(
    str(i)
    for i in range(1, 18)
)
