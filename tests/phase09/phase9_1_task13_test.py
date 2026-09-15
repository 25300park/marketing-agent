from executive_console_action_availability import evaluate_action_availability
r=evaluate_action_availability(role="CEO",action="PREPARE_DECISION",governance_state="READY")
assert r["available"] is True and r["execution_authority"]=="NONE"
r2=evaluate_action_availability(role="CEO",action="EXECUTE_MARKETING",governance_state="READY")
assert r2["available"] is False
print("P91_TASK_13_ACTION_AVAILABILITY = PASS")