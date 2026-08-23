def bind_ceo_criteria(criteria):
    rows=sorted(set(criteria or []))
    return {"ceo_criteria":rows,"criteria_bound":bool(rows),"new_policy_engine_created":False,"immutable":True}
