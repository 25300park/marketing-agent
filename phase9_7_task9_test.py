from executive_human_decision_console_followup import build_followup_view
r=build_followup_view(review_date="2026-09-30",followup_required=True,owner_role="CEO")
assert r["followup_required"] is True and r["owner_role"]=="CEO"
print("P97_TASK_09_FOLLOWUP = PASS")