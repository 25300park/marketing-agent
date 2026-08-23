def build_selected_corrective_candidate_view(*,candidate_id,label,selected):
    return {"candidate_id":str(candidate_id),"label":str(label),"selected":bool(selected),"execution_authority":"NONE"}
