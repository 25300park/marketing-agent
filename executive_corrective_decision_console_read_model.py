from copy import deepcopy
def build_corrective_decision_read_model(aggregated):
    d=deepcopy(aggregated or {})
    return {
        "decisions":deepcopy(d.get("decisions",[])),
        "summary":deepcopy(d.get("summary",{})),
        "original_decision_mutation":False,
        "outcome_record_mutation":False,
        "auto_corrective_decision_performed":False,
        "auto_approval_performed":False,
        "auto_selection_performed":False,
        "execution_instruction_created":False,
        "execution_authority":"NONE",
    }
