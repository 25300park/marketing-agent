def build_scenario_benefit_view(*,expected_benefit,benefit_score,confidence):
    return {"expected_benefit":str(expected_benefit),"benefit_score":float(benefit_score or 0),"confidence":float(confidence or 0),"read_only":True}
