from executive_review_schedule import evaluate_review_due
assert evaluate_review_due(review_at="2026-08-23T00:00:00Z",reference_at="2026-08-24T00:00:00Z")["review_due"] is True
print("EI_867_SCHEDULE_GATE_PASS = True")