from copy import deepcopy
def adapt_phase8_scenario_read_model(src):
    d=deepcopy(src or {})
    return {
        "source_phase":"PHASE8",
        "scenario_id":d.get("scenario_id"),
        "question":d.get("question"),
        "options":deepcopy(d.get("options",[])),
        "scenario_recalculation_performed":False,
        "option_generation_performed":False,
        "option_score_mutation_performed":False,
        "read_only":True,
    }
