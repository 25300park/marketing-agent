# -*- coding: utf-8 -*-
from executive_decision_relationships import classify_relationship

def require(condition, marker):
    if not condition:
        raise AssertionError(marker)
    print(marker, "= PASS")

print("=== PHASE 8-3 TASK 4 RELATIONSHIP ANALYSIS ===")

supports = classify_relationship(
    {"state": "POSITIVE", "scope_id": "CMP-1"},
    {"state": "IMPROVING", "scope_id": "CMP-1"},
)
require(supports["relationship"] == "SUPPORTS", "EI_834_SUPPORTS")

contradicts = classify_relationship(
    {"state": "POSITIVE", "scope_id": "CMP-1"},
    {"state": "DECLINING", "scope_id": "CMP-1"},
)
require(contradicts["relationship"] == "CONTRADICTS", "EI_834_CONTRADICTS")

correlated = classify_relationship(
    {"state": "NEGATIVE", "scope_id": "CMP-1"},
    {"state": "DECLINING", "scope_id": "CMP-1"},
)
require(correlated["relationship"] == "CORRELATED", "EI_834_CORRELATED")
require(correlated["causal_claim"] is False, "EI_834_NO_CAUSAL_CLAIM")

dependent = classify_relationship(
    {"state": "POSITIVE", "scope_id": "CMP-1", "depends_on": "KPI-9"},
    {"state": "STABLE", "scope_id": "CMP-1", "evidence_id": "KPI-9"},
)
require(dependent["relationship"] == "DEPENDENT", "EI_834_DEPENDENT")

unknown = classify_relationship(
    {"state": "UNKNOWN", "scope_id": "CMP-1"},
    {"state": "IMPROVING", "scope_id": "CMP-1"},
)
require(unknown["relationship"] == "UNKNOWN", "EI_834_UNKNOWN")

causal = classify_relationship(
    {"state": "NEGATIVE", "scope_id": "CMP-1"},
    {"state": "DECLINING", "scope_id": "CMP-1"},
    causal_evidence=True,
)
require(causal["causal_claim"] is True, "EI_834_EXPLICIT_CAUSAL")

print("PHASE8_3_TASK4 = PASS")
