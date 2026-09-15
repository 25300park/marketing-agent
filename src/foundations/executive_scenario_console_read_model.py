from copy import deepcopy
def build_scenario_console_read_model(aggregated):
    d=deepcopy(aggregated or {})
    return {
        "scenarios":deepcopy(d.get("scenarios",[])),
        "summary":deepcopy(d.get("summary",{})),
        "mode":"READ_ONLY",
        "business_state_mutation":False,
        "scenario_recalculation_performed":False,
        "option_generation_performed":False,
        "option_score_mutation_performed":False,
        "auto_selection_performed":False,
        "execution_authority":"NONE",
    }
