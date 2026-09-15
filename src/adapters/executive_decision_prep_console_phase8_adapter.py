from copy import deepcopy
def adapt_phase8_decision_preparation(src):
    d=deepcopy(src or {})
    return {
        "source_phase":"PHASE8",
        "decision_id":d.get("decision_id"),
        "question":d.get("question"),
        "confidence":d.get("confidence",0),
        "risk_state":d.get("risk_state","UNKNOWN"),
        "readiness":d.get("readiness","UNKNOWN"),
        "evidence_state":d.get("evidence_state","UNKNOWN"),
        "alternatives":deepcopy(d.get("alternatives",[])),
        "decision_generation_performed":False,
        "readiness_reclassification_performed":False,
        "confidence_mutation_performed":False,
        "risk_recalculation_performed":False,
        "auto_selection_performed":False,
        "auto_approval_performed":False,
        "read_only":True,
    }
