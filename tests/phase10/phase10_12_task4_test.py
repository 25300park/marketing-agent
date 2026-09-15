from src.orchestration.runtime_publisher_ceo_binding import bind_ceo_approval_for_publisher
r=bind_ceo_approval_for_publisher(ceo_approval_record_id="ca1",ceo_state="APPROVED",immutable=True,ceo_approval_fingerprint="cfp2")
assert r["binding_state"]=="VALID"
print("P1012_TASK_04_CEO_BINDING = PASS")