def evaluate_rate_limit_boundary(*,identity_count,identity_limit,endpoint_count,endpoint_limit,privileged_action_count,privileged_action_limit):
    blocked=(identity_count>identity_limit or endpoint_count>endpoint_limit or privileged_action_count>privileged_action_limit)
    return {"rate_limit_state":"BLOCKED" if blocked else "ALLOW","abuse_boundary_active":True}
