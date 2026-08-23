def build_corrective_cost_benefit_view(*,cost_score,benefit_score,confidence,currency):
    return {"cost_score":float(cost_score or 0),"benefit_score":float(benefit_score or 0),"confidence":float(confidence or 0),"currency":str(currency),"read_only":True}
