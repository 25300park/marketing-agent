ALLOWED_ACTIONS={
"CEO":{"REVIEW_ADVISORY","PREPARE_DECISION","RECORD_DECISION","REVIEW_CORRECTIVE"},
"CMO":{"REVIEW_ADVISORY","PREPARE_DECISION","REVIEW_CORRECTIVE"},
"QA":set(),"VIEWER":set()
}
FORBIDDEN_ACTIONS={"EXECUTE_MARKETING","PUBLISH_CONTENT","CHANGE_BUDGET","APPLY_POLICY","CHANGE_PROVIDER","AUTO_APPROVE","AUTO_EXECUTE"}
def evaluate_action_availability(*,role,action,governance_state):
    a=str(action).upper(); r=str(role).upper()
    available=a not in FORBIDDEN_ACTIONS and a in ALLOWED_ACTIONS.get(r,set()) and str(governance_state).upper() not in ("BLOCKED","UNKNOWN")
    return {"available":available,"role":r,"action":a,"governance_state":str(governance_state).upper(),"execution_authority":"NONE"}
