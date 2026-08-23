from executive_followup_trigger_classification import classify_followup_trigger
assert classify_followup_trigger(effectiveness="INEFFECTIVE",risk_state="NONE",material_negative_count=0)=="REVIEW_REQUIRED"
assert classify_followup_trigger(effectiveness="EFFECTIVE",risk_state="NONE",material_negative_count=0)=="NONE"
print("EI_81610_FOLLOWUP_TRIGGER_GATE_PASS = True")