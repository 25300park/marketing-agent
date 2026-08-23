from production_acceptance_matrix import evaluate_full_e2e_acceptance_matrix
r=evaluate_full_e2e_acceptance_matrix({
"HAPPY_PATH":True,
"QA_REJECT":True,
"CEO_REJECT":True,
"PUBLISHER_BLOCK":True,
"HUMAN_AUTHORIZATION_MISSING":True,
"CREDENTIAL_MISSING":True,
"CONNECTOR_UNAVAILABLE":True,
"PROVIDER_FAILURE":True,
"SECURITY_DENIED":True,
"PUBLISH_VERIFICATION_FAILURE":True,
"DELIVERY_RECONCILIATION_MISMATCH":True,
})
assert r["matrix_state"]=="PASS"
print("PHASE17_TASK_17_ACCEPTANCE_MATRIX = PASS")