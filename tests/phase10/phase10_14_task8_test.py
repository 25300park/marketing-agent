from src.orchestration.runtime_publish_authorization_payload_lock import recheck_payload_fingerprint_lock
r=recheck_payload_fingerprint_lock(prepared_payload_fingerprint="pfp",authorization_payload_fingerprint="pfp")
assert r["payload_lock_valid"] is True
print("P1014_TASK_08_PAYLOAD_LOCK = PASS")