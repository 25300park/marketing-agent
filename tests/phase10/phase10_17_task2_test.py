from src.orchestration.runtime_delivery_reconciliation_verification_intake import intake_publish_verification
r=intake_publish_verification({"publish_verification_record_id":"pvr1","verification_state":"VERIFIED","immutable":True,"external_resource_id":"ext1"})
assert r["intake_state"]=="VALID"
print("P1017_TASK_02_VERIFICATION_INTAKE = PASS")