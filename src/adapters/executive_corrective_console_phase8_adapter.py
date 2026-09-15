from copy import deepcopy
def adapt_phase8_corrective_read_model(src):
    d=deepcopy(src or {})
    return {
        "source_phase":"PHASE8",
        "case_id":d.get("case_id"),
        "decision_id":d.get("decision_id"),
        "variance_value":d.get("variance_value"),
        "root_cause":d.get("root_cause"),
        "candidates":deepcopy(d.get("candidates",[])),
        "readiness":d.get("readiness","UNKNOWN"),
        "evidence_refs":sorted(set(d.get("evidence_refs",[]) or [])),
        "auto_corrective_action_performed":False,
        "decision_reversal_performed":False,
        "candidate_selection_performed":False,
        "campaign_mutation_performed":False,
        "budget_change_performed":False,
        "policy_change_performed":False,
        "execution_authority":"NONE",
        "read_only":True,
    }
