from copy import deepcopy
def build_corrective_decision_rationale(*,record_id,summary,reason_codes,evidence_refs):
    return {"record_id":str(record_id),"summary":str(summary),"reason_codes":sorted(set(str(x).upper() for x in (reason_codes or []))),"evidence_refs":sorted(set(deepcopy(evidence_refs or [])))}
