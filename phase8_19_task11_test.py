from executive_corrective_governance_accountability import build_corrective_accountability
r=build_corrective_accountability(record_id="cr1",owner_role="CEO",followup_due="2026-09-23",followup_required=True)
assert r["accountability_state"]=="ACTIVE" and r["followup_required"] is True
print("EI_81911_ACCOUNTABILITY_GATE_PASS = True")