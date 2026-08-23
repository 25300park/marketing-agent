def build_strategic_option_view(*,option_id,scenario_id,label,readiness):
    return {"option_id":str(option_id),"scenario_id":str(scenario_id),"label":str(label),"readiness":str(readiness or "UNKNOWN").upper(),"read_only":True}
