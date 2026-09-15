from copy import deepcopy
def bind_corrective_approval_evidence(*,record_id,packet_refs,evidence_refs):
    return {"record_id":str(record_id),"packet_refs":sorted(set(deepcopy(packet_refs or []))),"evidence_refs":sorted(set(deepcopy(evidence_refs or [])))}
