from executive_execution_authorization_target import confirm_authorized_target
r=confirm_authorized_target(target_type="CAMPAIGN",target_id="campaign_001",confirmed=True)
assert r["target_confirmed"] is True
print("P912_TASK_04_TARGET = PASS")