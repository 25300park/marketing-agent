def build_decision_case_view(*,decision_id,question,readiness,source_ref):
    return {"decision_id":str(decision_id),"question":str(question),"readiness":str(readiness or "UNKNOWN").upper(),"source_ref":str(source_ref),"read_only":True}
