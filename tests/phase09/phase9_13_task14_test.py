from executive_controlled_execution_rollback import prepare_rollback_trigger
r=prepare_rollback_trigger(execution_state="PARTIAL",rollback_strategy="RESTORE_PREVIOUS_STATE")
assert r["rollback_required"] is True and r["rollback_executed"] is False
print("P913_TASK_14_ROLLBACK = PASS")