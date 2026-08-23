from copy import deepcopy
def build_governance_closure_packet(*,record,rationale,selected_actions,rejected_actions,accountability,trace,closure_state,evidence_refs):
    return {"record":deepcopy(record),"rationale":deepcopy(rationale),"selected_actions":deepcopy(selected_actions or []),"rejected_actions":deepcopy(rejected_actions or []),"accountability":deepcopy(accountability),"trace":deepcopy(trace),"closure_state":str(closure_state),"evidence_refs":sorted(set(deepcopy(evidence_refs or []))),"decision_authority":"HUMAN_ONLY","execution_authority":"NONE"}
