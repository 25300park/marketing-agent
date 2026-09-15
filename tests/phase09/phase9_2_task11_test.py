from executive_dashboard_outcome_queue import build_outcome_review_queue
r=build_outcome_review_queue([{"case_id":"o1","followup_trigger":"REVIEW_REQUIRED"},{"case_id":"o2","followup_trigger":"NONE"}])
assert len(r)==1 and r[0]["case_id"]=="o1"
print("P92_TASK_11_OUTCOME_QUEUE = PASS")