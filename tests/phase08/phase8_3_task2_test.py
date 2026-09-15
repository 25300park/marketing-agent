# -*- coding: utf-8 -*-
from executive_decision_signals import build_decision_signal

def require(condition, marker):
    if not condition:
        raise AssertionError(marker)
    print(marker, "= PASS")

print("=== PHASE 8-3 TASK 2 DECISION SIGNAL EXTRACTION ===")

positive = build_decision_signal(
    signal_id="SIG-1",
    signal_type="PERFORMANCE",
    scope_type="CAMPAIGN",
    scope_id="CMP-1",
    value=120,
    baseline_value=100,
    source_refs=["KPI-1"],
    freshness="FRESH",
    confidence=0.90,
    observed_at="2026-08-27T00:00:00+09:00",
)
require(positive["state"] == "POSITIVE", "EI_832_POSITIVE")
require(positive["delta"] == 20, "EI_832_DELTA")

negative = build_decision_signal(
    signal_id="SIG-2",
    signal_type="PERFORMANCE",
    scope_type="CAMPAIGN",
    scope_id="CMP-1",
    value=80,
    baseline_value=100,
    source_refs=["KPI-2"],
    freshness="FRESH",
    confidence=0.90,
    observed_at="2026-08-27T00:00:00+09:00",
)
require(negative["state"] == "NEGATIVE", "EI_832_NEGATIVE")

neutral = build_decision_signal(
    signal_id="SIG-3",
    signal_type="PERFORMANCE",
    scope_type="CAMPAIGN",
    scope_id="CMP-1",
    value=100,
    baseline_value=100,
    source_refs=["KPI-3"],
    freshness="FRESH",
    confidence=0.90,
    observed_at="2026-08-27T00:00:00+09:00",
)
require(neutral["state"] == "NEUTRAL", "EI_832_NEUTRAL")
require(neutral["delta"] == 0, "EI_832_ZERO_PRESERVED")

unknown = build_decision_signal(
    signal_id="SIG-4",
    signal_type="PERFORMANCE",
    scope_type="CAMPAIGN",
    scope_id="CMP-1",
    value=None,
    baseline_value=100,
    source_refs=["KPI-4"],
    freshness="FRESH",
    confidence=0.50,
    observed_at="2026-08-27T00:00:00+09:00",
)
require(unknown["state"] == "UNKNOWN", "EI_832_MISSING_UNKNOWN")
require(unknown["value"] is None, "EI_832_MISSING_NOT_ZERO")

incomplete = build_decision_signal(
    signal_id="SIG-5",
    signal_type="PERFORMANCE",
    scope_type="CAMPAIGN",
    scope_id="CMP-1",
    value=50,
    baseline_value=None,
    source_refs=[],
    freshness="UNKNOWN",
    confidence=0.10,
    observed_at="2026-08-27T00:00:00+09:00",
)
require(incomplete["state"] == "INCOMPLETE", "EI_832_INCOMPLETE")

require(
    positive["source_refs"] == ["KPI-1"],
    "EI_832_SOURCE_REFS",
)
positive["source_refs"].append("MUTATION")
positive2 = build_decision_signal(
    signal_id="SIG-1",
    signal_type="PERFORMANCE",
    scope_type="CAMPAIGN",
    scope_id="CMP-1",
    value=120,
    baseline_value=100,
    source_refs=["KPI-1"],
    freshness="FRESH",
    confidence=0.90,
    observed_at="2026-08-27T00:00:00+09:00",
)
require(
    positive2["source_refs"] == ["KPI-1"],
    "EI_832_COPY_ISOLATION",
)

print("PHASE8_3_TASK2 = PASS")
