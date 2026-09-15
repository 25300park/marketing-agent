from executive_outcome_console_followup_trigger import build_followup_trigger_view
r=build_followup_trigger_view(trigger="REVIEW_REQUIRED",reason="Material variance",source_state="PHASE8")
assert r["trigger"]=="REVIEW_REQUIRED" and r["execution_authority"]=="NONE"
print("P98_TASK_11_FOLLOWUP_TRIGGER = PASS")