from copy import deepcopy
def build_rollback_preparation(*,required,strategy,target_state,owner_role,evidence_refs):
    return {"rollback_required":bool(required),"rollback_strategy":str(strategy),"rollback_target_state":str(target_state),"rollback_owner":str(owner_role),"rollback_evidence_refs":sorted(set(deepcopy(evidence_refs or []))),"execution_authority":"NONE","rollback_execution":False}
