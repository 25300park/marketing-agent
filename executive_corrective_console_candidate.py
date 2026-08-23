def build_corrective_action_candidate_view(*,candidate_id,label,readiness,source_ref):
    return {"candidate_id":str(candidate_id),"label":str(label),"readiness":str(readiness).upper(),"source_ref":str(source_ref),"execution_authority":"NONE","read_only":True}
