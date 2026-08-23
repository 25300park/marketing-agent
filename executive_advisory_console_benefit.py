def build_expected_benefit_view(*,benefit,benefit_score,confidence):
    return {"benefit":str(benefit),"benefit_score":float(benefit_score or 0),"confidence":float(confidence or 0),"read_only":True}
