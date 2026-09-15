def evaluate_runtime_state_consistency(**s):
    qa=str(s.get("qa_state") or "UNKNOWN").upper()
    ceo=str(s.get("ceo_state") or "UNKNOWN").upper()
    pub=str(s.get("publisher_state") or "UNKNOWN").upper()
    auth=str(s.get("authorization_state") or "UNKNOWN").upper()
    exe=str(s.get("execution_state") or "UNKNOWN").upper()
    ver=str(s.get("verification_state") or "UNKNOWN").upper()
    clo=str(s.get("closure_state") or "UNKNOWN").upper()
    reasons=[]
    if qa in ("FAIL","BLOCKED") and ceo=="APPROVED": reasons.append("QA_CEO_CONFLICT")
    if pub=="PUBLISH_READY" and ceo not in ("APPROVED","NOT_REQUIRED"): reasons.append("PUBLISHER_CEO_CONFLICT")
    if exe=="EXECUTED" and auth!="AUTHORIZED": reasons.append("EXECUTION_AUTHORIZATION_CONFLICT")
    if clo=="CLOSED" and ver!="VERIFIED": reasons.append("CLOSURE_VERIFICATION_CONFLICT")
    if reasons: state="ATTENTION_REQUIRED"
    elif "UNKNOWN" in (qa,ceo,pub,auth,exe,ver,clo): state="UNKNOWN"
    else: state="CONSISTENT"
    return {"state_consistency":state,"state_consistent":state=="CONSISTENT","consistency_reasons":reasons}
