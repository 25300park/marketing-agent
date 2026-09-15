from src.orchestration.runtime_retry_manual_review import evaluate_manual_review
r=evaluate_manual_review(failure_category="INTEGRITY",repeated_failure=False,ambiguous_partial=False,provider_mismatch=False)
assert r["manual_review_required"] is True
print("P109_TASK_14_MANUAL_REVIEW = PASS")