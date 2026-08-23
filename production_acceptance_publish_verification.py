def evaluate_publish_verification_scenario(*,verification_id,execution_present,provider_resource_present,target_consistent,payload_consistent):
    valid=bool(verification_id and execution_present)
    if not valid:
        return {"acceptance_state":"FAIL","verification_state":"BLOCKED"}
    passed=bool(provider_resource_present and target_consistent and payload_consistent)
    return {"acceptance_state":"PASS","verification_state":"PUBLISH_VERIFIED" if passed else "VERIFICATION_FAILED"}
