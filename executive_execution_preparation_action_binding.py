def bind_corrective_action(*,corrective_decision_id,candidate_id,action_type):
    return {"corrective_decision_id":str(corrective_decision_id),"candidate_id":str(candidate_id),"action_type":str(action_type).upper(),"binding_state":"BOUND","execution_authority":"NONE","read_only":True}
