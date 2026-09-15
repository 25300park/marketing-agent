from executive_decision_accountability import build_decision_accountability
r=build_decision_accountability(decision_id="d1",owner_role="CEO",review_due="2026-09-23",followup_required=True)
assert r["accountability_state"]=="ACTIVE" and r["followup_required"] is True
print("EI_81510_ACCOUNTABILITY_GATE_PASS = True")