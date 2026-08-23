def evaluate_console_action_boundary(*,action,canonical_api,authority_check,direct_db_mutation,direct_state_mutation,direct_connector_call,direct_secret_access):
    violations=any((direct_db_mutation,direct_state_mutation,direct_connector_call,direct_secret_access))
    ok=bool(canonical_api and authority_check and not violations)
    return {"action":action,"action_state":"AUTHORIZED" if ok else "BLOCKED","direct_mutation_allowed":False}
