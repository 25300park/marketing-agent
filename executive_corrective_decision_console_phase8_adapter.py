from copy import deepcopy
def adapt_phase8_corrective_governance_record(src):
    d=deepcopy(src or {})
    return {
        "source_phase":"PHASE8",
        "corrective_decision_id":d.get("corrective_decision_id"),
        "original_decision_id":d.get("original_decision_id"),
        "decision_state":d.get("decision_state","UNKNOWN"),
        "decision_origin":d.get("decision_origin","UNKNOWN"),
        "selected_candidate_id":d.get("selected_candidate_id"),
        "evidence_refs":sorted(set(d.get("evidence_refs",[]) or [])),
        "auto_corrective_decision_performed":False,
        "auto_approval_performed":False,
        "auto_selection_performed":False,
        "execution_instruction_created":False,
        "execution_authority":"NONE",
    }
