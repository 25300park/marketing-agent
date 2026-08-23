def build_execution_result_intake(*,execution_id,execution_state,immutable,source_ref):
    state=str(execution_state or "UNKNOWN").upper()
    valid=bool(execution_id) and bool(immutable) and state not in ("UNKNOWN","BLOCKED")
    return {"execution_id":str(execution_id),"execution_state":state,"immutable":bool(immutable),"source_ref":str(source_ref),"intake_state":"VALID" if valid else "BLOCKED"}
