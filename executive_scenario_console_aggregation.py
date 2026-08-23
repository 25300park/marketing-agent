from copy import deepcopy
def aggregate_scenario_console(scenarios):
    rows=[deepcopy(x) for x in (scenarios or [])]
    rows.sort(key=lambda x:str(x.get("scenario_id","")))
    total_options=0; ready=0; blocked=0
    for s in rows:
        opts=s.get("options",[]) or []
        total_options += len(opts)
        ready += sum(1 for x in opts if str(x.get("readiness") or "").upper()=="READY")
        blocked += sum(1 for x in opts if str(x.get("readiness") or "").upper()=="BLOCKED")
    return {
        "scenarios":rows,
        "summary":{"total_scenarios":len(rows),"total_options":total_options,"ready_options":ready,"blocked_options":blocked},
        "scenario_recalculation_performed":False,
        "option_generation_performed":False,
        "option_score_mutation_performed":False,
    }
