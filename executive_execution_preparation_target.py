VALID_TARGET_TYPES={"CAMPAIGN","CONTENT","AUDIENCE","SCHEDULE","WORKFLOW","POLICY_REFERENCE","OTHER"}
def resolve_execution_target(*,target_type,target_id,source_ref):
    t=str(target_type or "OTHER").upper()
    resolved=bool(target_id) and t in VALID_TARGET_TYPES
    return {"target_type":t,"target_id":str(target_id),"source_ref":str(source_ref),"resolved":resolved,"execution_authority":"NONE"}
