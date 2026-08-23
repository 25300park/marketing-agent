from copy import deepcopy
def adapt_phase8_human_decision_record(src):
    d=deepcopy(src or {})
    return {
        "source_phase":"PHASE8",
        "decision_id":d.get("decision_id"),
        "decision_state":d.get("decision_state","UNKNOWN"),
        "decision_origin":d.get("decision_origin","UNKNOWN"),
        "selected_option_id":d.get("selected_option_id"),
        "evidence_refs":sorted(set(d.get("evidence_refs",[]) or [])),
        "auto_decision_performed":False,
        "auto_approval_performed":False,
        "auto_selection_performed":False,
        "execution_instruction_created":False,
        "execution_authority":"NONE",
    }
