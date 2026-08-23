def build_acceptance_scenario_registry(scenarios):
    items=tuple(dict.fromkeys(str(x).upper() for x in (scenarios or [])))
    return {"registry_ready":bool(items),"scenarios":items,"immutable":True}
