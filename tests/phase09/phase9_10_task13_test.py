from executive_corrective_decision_console_accountability import build_corrective_decision_accountability
r=build_corrective_decision_accountability(corrective_decision_id="cd1",decision_maker_role="CEO",accountability_owner="CMO",review_date="2026-09-30")
assert r["accountability_state"]=="ACTIVE"
print("P910_TASK_13_ACCOUNTABILITY = PASS")