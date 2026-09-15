from executive_human_decision_console_accountability import build_human_decision_accountability
r=build_human_decision_accountability(decision_id="d1",decision_maker_role="CEO",accountability_owner="CEO",review_date="2026-09-30")
assert r["accountability_state"]=="ACTIVE"
print("P97_TASK_13_ACCOUNTABILITY = PASS")