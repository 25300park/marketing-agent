from src.orchestration.runtime_publish_preparation_integrity import freeze_publish_payload
a=freeze_publish_payload({"title":"x","tags":["b","a"]})
b=freeze_publish_payload({"tags":["a","b"],"title":"x"})
assert a["payload_fingerprint"]==b["payload_fingerprint"]
assert a["immutable"] is True
print("P1013_TASK_07_PAYLOAD_FREEZE = PASS")