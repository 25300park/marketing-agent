from copy import deepcopy
def bind_execution_lineage(*,corrective_decision_id,original_decision_id,outcome_case_id,corrective_case_id,evidence_refs):
    return {"corrective_decision_id":str(corrective_decision_id),"original_decision_id":str(original_decision_id),"outcome_case_id":str(outcome_case_id),"corrective_case_id":str(corrective_case_id),"evidence_refs":sorted(set(deepcopy(evidence_refs or []))),"immutable_refs":True}
