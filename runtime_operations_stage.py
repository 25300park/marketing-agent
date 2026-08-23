def resolve_runtime_operations_stage(**s):
    clo=str(s.get("closure_state") or "UNKNOWN").upper()
    ver=str(s.get("verification_state") or "UNKNOWN").upper()
    exe=str(s.get("execution_state") or "UNKNOWN").upper()
    auth=str(s.get("authorization_state") or "UNKNOWN").upper()
    prep=str(s.get("preparation_state") or "UNKNOWN").upper()
    pub=str(s.get("publisher_state") or "UNKNOWN").upper()
    ceo=str(s.get("ceo_state") or "UNKNOWN").upper()
    qa=str(s.get("qa_state") or "UNKNOWN").upper()
    result=str(s.get("result_state") or "UNKNOWN").upper()
    dispatch=str(s.get("dispatch_state") or "UNKNOWN").upper()
    if clo=="ATTENTION_REQUIRED": stage="ATTENTION_REQUIRED"
    elif clo=="CLOSED": stage="CLOSED"
    elif ver not in ("UNKNOWN","PENDING",""): stage="PUBLISH_VERIFICATION"
    elif exe not in ("UNKNOWN","PENDING",""): stage="PUBLISH_EXECUTION"
    elif auth not in ("UNKNOWN","PENDING",""): stage="PUBLISH_AUTHORIZATION"
    elif prep not in ("UNKNOWN","PENDING",""): stage="PUBLISH_PREPARATION"
    elif pub not in ("UNKNOWN","PENDING",""): stage="PUBLISHER_GATE"
    elif ceo not in ("UNKNOWN","PENDING",""): stage="CEO_APPROVAL"
    elif qa not in ("UNKNOWN","PENDING",""): stage="QA"
    elif result not in ("UNKNOWN","PENDING",""): stage="RESULT"
    elif dispatch not in ("UNKNOWN","PENDING",""): stage="DISPATCH"
    else: stage="REQUEST"
    return {"current_stage":stage,"forced_advance":False}
