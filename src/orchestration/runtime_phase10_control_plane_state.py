def verify_governance_gate_integrity(*,qa_state,ceo_state,publisher_state):
    valid=str(qa_state).upper()=="PASS" and str(ceo_state).upper() in ("APPROVED","NOT_REQUIRED") and str(publisher_state).upper()=="PUBLISH_READY"
    return {"governance_integrity_valid":valid}
def verify_publish_preparation_authorization_integrity(*,preparation_state,authorization_state):
    valid=str(preparation_state).upper()=="PREPARED" and str(authorization_state).upper()=="AUTHORIZED"
    return {"preparation_authorization_integrity_valid":valid}
def verify_verification_closure_integrity(*,verification_state,closure_state):
    valid=str(verification_state).upper()=="VERIFIED" and str(closure_state).upper()=="CLOSED"
    return {"verification_closure_integrity_valid":valid}
def verify_phase10_state_consistency(**s):
    expected=(("qa_state","PASS"),("ceo_state","APPROVED"),("publisher_state","PUBLISH_READY"),("preparation_state","PREPARED"),("authorization_state","AUTHORIZED"),("execution_state","EXECUTED"),("verification_state","VERIFIED"),("closure_state","CLOSED"))
    reasons=[k for k,v in expected if str(s.get(k) or "UNKNOWN").upper()!=v]
    return {"state_consistent":not reasons,"state_consistency":"CONSISTENT" if not reasons else "INCONSISTENT","inconsistency_reasons":reasons}
