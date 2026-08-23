from runtime_publish_authorization_classification import classify_publish_authorization_state
assert classify_publish_authorization_state(decision="AUTHORIZE",human_role_valid=True,scope_valid=True,payload_lock_valid=True,evidence_complete=True,readiness_valid=True,preparation_valid=True)["authorization_state"]=="AUTHORIZED"
assert classify_publish_authorization_state(decision="REJECT",human_role_valid=True,scope_valid=True,payload_lock_valid=True,evidence_complete=True,readiness_valid=True,preparation_valid=True)["authorization_state"]=="REJECTED"
print("P1014_TASK_13_CLASSIFICATION = PASS")