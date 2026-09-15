from src.orchestration.runtime_publish_preparation_payload import intake_publish_payload_preview
r=intake_publish_payload_preview({"title":"x","body":"y"},preview_only=True,external_delivery_allowed=False)
assert r["intake_state"]=="VALID"
print("P1013_TASK_06_PAYLOAD_INTAKE = PASS")