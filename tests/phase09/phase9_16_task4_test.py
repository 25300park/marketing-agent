from executive_recovery_authorization_path import select_recovery_path
r=select_recovery_path(selected_path="RETRY",allowed_paths=["RETRY","ROLLBACK","MANUAL_INTERVENTION"])
assert r["selection_state"]=="VALID" and r["selected_path"]=="RETRY"
print("P916_TASK_04_PATH = PASS")