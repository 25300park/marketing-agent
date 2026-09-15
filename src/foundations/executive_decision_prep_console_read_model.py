from copy import deepcopy
def build_decision_preparation_read_model(aggregated):
    d=deepcopy(aggregated or {})
    return {
        "decisions":deepcopy(d.get("decisions",[])),
        "summary":deepcopy(d.get("summary",{})),
        "mode":"READ_ONLY",
        "business_state_mutation":False,
        "decision_generation_performed":False,
        "readiness_reclassification_performed":False,
        "confidence_mutation_performed":False,
        "risk_recalculation_performed":False,
        "auto_selection_performed":False,
        "auto_approval_performed":False,
        "decision_authority":"NONE",
        "execution_authority":"NONE",
    }
