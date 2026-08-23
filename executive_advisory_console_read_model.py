from copy import deepcopy
def build_advisory_console_read_model(aggregated):
    d=deepcopy(aggregated or {})
    return {
        "advisories":deepcopy(d.get("advisories",[])),
        "summary":deepcopy(d.get("summary",{})),
        "mode":"READ_ONLY",
        "business_state_mutation":False,
        "recommendation_recalculation_performed":False,
        "priority_mutation_performed":False,
        "confidence_mutation_performed":False,
        "execution_authority":"NONE",
    }
