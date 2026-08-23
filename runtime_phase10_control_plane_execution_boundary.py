def verify_publish_execution_integrity(*,authorization_state,execution_state,publish_idempotency_key):
    valid=str(authorization_state).upper()=="AUTHORIZED" and str(execution_state).upper()=="EXECUTED" and bool(publish_idempotency_key)
    return {"publish_execution_integrity_valid":valid}
def verify_external_execution_boundary(**actions):
    violations=[k for k,v in actions.items() if bool(v)]
    return {"execution_boundary_valid":not violations,"violations":sorted(violations)}
