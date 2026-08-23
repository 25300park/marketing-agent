from executive_policy_review_record import build_policy_review_record
r=build_policy_review_record(proposal_id="p1",reviewer_role="CEO",decision_state="APPROVED_FOR_MANUAL_ADOPTION",review_note="approved")
assert r["authority"]=="HUMAN_ONLY"
print("EI_889_HUMAN_REVIEW_GATE_PASS = True")