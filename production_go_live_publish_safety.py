def evaluate_publish_delivery_safety(*,qa_present,ceo_approval_present,publisher_gate_present,human_authorization_present,credential_available,connector_healthy,security_authorized):
    ok=all((qa_present,ceo_approval_present,publisher_gate_present,human_authorization_present,credential_available,connector_healthy,security_authorized))
    return {"publish_safety_state":"PASS" if ok else "BLOCKED","external_publish_allowed":bool(ok)}
