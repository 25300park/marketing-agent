from src.orchestration.runtime_publish_verification_classification import classify_publish_verification_state
assert classify_publish_verification_state(eligible=True,readback_ok=True,resource_found=True,target_match=True,channel_match=True,payload_match=True,provider_healthy=True)["verification_state"]=="VERIFIED"
assert classify_publish_verification_state(eligible=True,readback_ok=True,resource_found=True,target_match=False,channel_match=True,payload_match=True,provider_healthy=True)["verification_state"]=="MISMATCH"
assert classify_publish_verification_state(eligible=True,readback_ok=False,resource_found=False,target_match=False,channel_match=False,payload_match=False,provider_healthy=False)["verification_state"]=="FAILED"
print("P1016_TASK_13_CLASSIFICATION = PASS")