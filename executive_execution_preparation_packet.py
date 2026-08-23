from copy import deepcopy
def build_execution_preparation_packet(**kwargs):
    packet=deepcopy(kwargs)
    packet["preparation_id"]=str(packet.get("preparation_id"))
    packet["corrective_decision_id"]=str(packet.get("corrective_decision_id"))
    packet["original_decision_id"]=str(packet.get("original_decision_id"))
    packet["outcome_case_id"]=str(packet.get("outcome_case_id"))
    packet["corrective_case_id"]=str(packet.get("corrective_case_id"))
    packet["candidate_id"]=str(packet.get("candidate_id"))
    packet["state"]=str(packet.get("state","UNKNOWN")).upper()
    packet["version"]=int(packet.get("version",1))
    packet["evidence_refs"]=sorted(set(packet.get("evidence_refs",[]) or []))
    packet["immutable"]=True
    packet["execution_authorized"]=False
    packet["execution_authority"]="NONE"
    packet["execution_performed"]=False
    return packet
