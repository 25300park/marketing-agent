from copy import deepcopy
def build_rejected_corrective_action_record(*,record_id,rejected_action_id,reason,evidence_refs):
    return {"record_id":str(record_id),"rejected_action_id":str(rejected_action_id),"reason":str(reason),"evidence_refs":sorted(set(deepcopy(evidence_refs or [])))}
