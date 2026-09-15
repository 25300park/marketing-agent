def classify_publisher_state(*,validation_passed,blocking_findings,dependencies_valid,payload_valid):
    state="PUBLISH_READY" if validation_passed and not blocking_findings and dependencies_valid and payload_valid else "BLOCKED"
    return {"publisher_state":state}
