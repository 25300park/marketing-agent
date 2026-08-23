def evaluate_publish_preparation_scenario(*,preparation_id,publisher_ready,target_bound,payload_locked,credential_ref_present):
    ok=bool(preparation_id and publisher_ready and target_bound and payload_locked and credential_ref_present)
    return {"acceptance_state":"PASS" if ok else "FAIL","preparation_state":"PREPARATION_READY" if ok else "BLOCKED"}
