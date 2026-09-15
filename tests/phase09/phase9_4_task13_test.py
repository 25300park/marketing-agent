from executive_advisory_console_review_state import build_advisory_review_state
r=build_advisory_review_state(advisory_id="a1",review_state="REVIEW",reviewer_role="CEO")
assert r["review_state"]=="REVIEW" and r["execution_authority"]=="NONE"
print("P94_TASK_13_REVIEW_STATE = PASS")