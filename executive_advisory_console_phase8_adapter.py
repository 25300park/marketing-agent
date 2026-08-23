from copy import deepcopy
def adapt_phase8_advisory_read_model(src):
    d=deepcopy(src or {})
    return {
        "source_phase":"PHASE8",
        "advisory_id":d.get("advisory_id"),
        "recommendation":d.get("recommendation"),
        "priority":d.get("priority"),
        "confidence":d.get("confidence",0),
        "risk_state":d.get("risk_state","UNKNOWN"),
        "readiness":d.get("readiness","UNKNOWN"),
        "evidence_refs":sorted(set(d.get("evidence_refs",[]) or [])),
        "recommendation_recalculation_performed":False,
        "priority_mutation_performed":False,
        "confidence_mutation_performed":False,
        "read_only":True,
    }
