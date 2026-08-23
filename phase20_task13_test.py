from production_go_live_publish_safety import evaluate_publish_delivery_safety
r=evaluate_publish_delivery_safety(qa_present=True,ceo_approval_present=True,publisher_gate_present=True,human_authorization_present=True,credential_available=True,connector_healthy=True,security_authorized=True)
assert r["publish_safety_state"]=="PASS" and r["external_publish_allowed"] is True
r2=evaluate_publish_delivery_safety(qa_present=False,ceo_approval_present=True,publisher_gate_present=True,human_authorization_present=True,credential_available=True,connector_healthy=True,security_authorized=True)
assert r2["publish_safety_state"]=="BLOCKED" and r2["external_publish_allowed"] is False
print("PHASE20_TASK_13_PUBLISH_SAFETY = PASS")