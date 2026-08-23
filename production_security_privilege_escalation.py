def evaluate_privilege_escalation_guard(*,current_role,requested_role,self_requested,explicit_grant):
    escalation=str(current_role).upper()!=str(requested_role).upper() and self_requested and not explicit_grant
    return {"escalation_state":"BLOCKED" if escalation else "ALLOW","self_elevation_allowed":False}
