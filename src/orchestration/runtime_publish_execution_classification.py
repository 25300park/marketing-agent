def classify_publish_execution_state(*,preconditions_valid,connector_invoked,accepted,external_resource_id):
    if not preconditions_valid:
        state="BLOCKED"
    elif connector_invoked and accepted and external_resource_id:
        state="EXECUTED"
    elif connector_invoked:
        state="FAILED"
    else:
        state="BLOCKED"
    return {"execution_state":state}
