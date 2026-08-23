from copy import deepcopy
def adapt_phase8_outcome_read_model(src):
    d=deepcopy(src or {})
    return {
        "source_phase":"PHASE8","case_id":d.get("case_id"),"decision_id":d.get("decision_id"),
        "expected_value":d.get("expected_value"),"actual_value":d.get("actual_value"),
        "variance_value":d.get("variance_value"),"effectiveness":d.get("effectiveness","UNKNOWN"),
        "followup_trigger":d.get("followup_trigger","UNKNOWN"),"followup_readiness":d.get("followup_readiness","UNKNOWN"),
        "evidence_refs":sorted(set(d.get("evidence_refs",[]) or [])),
        "outcome_fabrication_performed":False,"expected_outcome_mutation_performed":False,
        "variance_mutation_performed":False,"effectiveness_reclassification_performed":False,
        "followup_execution_performed":False,"decision_reversal_performed":False,"execution_authority":"NONE"
    }
