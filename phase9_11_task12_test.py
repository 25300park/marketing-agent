from executive_execution_preparation_rollback import build_rollback_preparation
r=build_rollback_preparation(required=True,strategy="RESTORE_PREVIOUS_STATE",target_state="ACTIVE",owner_role="CMO",evidence_refs=["e1"])
assert r["rollback_required"] is True and r["execution_authority"]=="NONE"
print("P911_TASK_12_ROLLBACK = PASS")