from operations_console_actions import evaluate_console_action_boundary
r=evaluate_console_action_boundary(action="QA_DECIDE",canonical_api=True,authority_check=True,direct_db_mutation=False,direct_state_mutation=False,direct_connector_call=False,direct_secret_access=False)
assert r["action_state"]=="AUTHORIZED"
r2=evaluate_console_action_boundary(action="DIRECT_DB_PATCH",canonical_api=False,authority_check=False,direct_db_mutation=True,direct_state_mutation=True,direct_connector_call=False,direct_secret_access=False)
assert r2["action_state"]=="BLOCKED"
print("PHASE16_TASK_16_ACTION_BOUNDARY = PASS")