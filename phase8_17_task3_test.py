from executive_followup_trigger_binding import bind_followup_trigger
r=bind_followup_trigger(review_id="r1",followup_trigger="REVIEW_REQUIRED",source_case_id="f1")
assert r["followup_trigger"]=="REVIEW_REQUIRED"
print("EI_8173_TRIGGER_BINDING_GATE_PASS = True")