from src.orchestration.runtime_publish_verification_consistency import verify_content_metadata_consistency
r=verify_content_metadata_consistency(target_match=True,channel_match=True,payload_match=True,metadata_match=True)
assert r["consistency_valid"] is True
print("P1016_TASK_11_CONSISTENCY = PASS")