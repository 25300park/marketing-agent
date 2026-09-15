from copy import deepcopy
def build_outcome_console_read_model(aggregated):
    d=deepcopy(aggregated or {})
    return {"cases":deepcopy(d.get("cases",[])),"summary":deepcopy(d.get("summary",{})),
        "mode":"READ_ONLY","decision_record_mutation":False,"expected_outcome_mutation":False,
        "outcome_fabrication_performed":False,"effectiveness_reclassification_performed":False,
        "followup_execution_performed":False,"decision_reversal_performed":False,"execution_authority":"NONE"}
