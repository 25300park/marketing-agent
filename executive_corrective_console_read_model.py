from copy import deepcopy
def build_corrective_console_read_model(aggregated):
    d=deepcopy(aggregated or {})
    return {
        "cases":deepcopy(d.get("cases",[])),
        "summary":deepcopy(d.get("summary",{})),
        "mode":"READ_ONLY",
        "decision_record_mutation":False,
        "outcome_record_mutation":False,
        "auto_corrective_action_performed":False,
        "decision_reversal_performed":False,
        "candidate_selection_performed":False,
        "budget_change_performed":False,
        "policy_change_performed":False,
        "execution_authority":"NONE",
    }
