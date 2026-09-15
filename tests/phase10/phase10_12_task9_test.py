from src.orchestration.runtime_publisher_payload_preview import bind_publish_payload_preview
r=bind_publish_payload_preview({"title":"x","body":"y"})
assert r["preview_only"] is True and r["external_delivery_allowed"] is False
print("P1012_TASK_09_PAYLOAD_PREVIEW = PASS")