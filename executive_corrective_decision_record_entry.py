from copy import deepcopy
def build_corrective_decision_record(*,record_id,corrective_decision_id,decision_state,decided_by_role,decided_at,evidence_refs):
    if not record_id or not corrective_decision_id or not decided_by_role: raise ValueError("CORRECTIVE_DECISION_RECORD_REQUIRED")
    return {"record_id":str(record_id),"corrective_decision_id":str(corrective_decision_id),"decision_state":str(decision_state or "UNKNOWN").upper(),"decided_by_role":str(decided_by_role),"decided_at":decided_at,"evidence_refs":sorted(set(deepcopy(evidence_refs or []))),"decision_origin":"HUMAN_MANUAL","execution_authority":"NONE"}
