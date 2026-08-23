def build_kpi_confidence_view(*,confidence,confidence_state):
    return {"confidence":float(confidence or 0),"confidence_state":str(confidence_state or "UNKNOWN").upper(),"read_only":True}
