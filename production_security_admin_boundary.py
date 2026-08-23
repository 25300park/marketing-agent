ALLOWED_ADMIN_ACTIONS={"READ_AUDIT","READ_HEALTH","READ_RUNTIME","MANAGE_NON_PRIVILEGED_CONFIG"}
FORBIDDEN_IMPLICIT={"PUBLISH_EXECUTION","CEO_APPROVE","QA_DECIDE","PUBLISH_GATE","HUMAN_PUBLISH_AUTHORIZE"}
def evaluate_admin_access_boundary(*,role,admin_permission,requested_action):
    action=str(requested_action).upper()
    ok=str(role).upper()=="ADMIN" and bool(admin_permission) and action in ALLOWED_ADMIN_ACTIONS and action not in FORBIDDEN_IMPLICIT
    return {"admin_boundary_state":"AUTHORIZED" if ok else "DENIED","implicit_publish_authority":False}
