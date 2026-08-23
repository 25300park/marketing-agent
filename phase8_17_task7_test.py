from executive_corrective_action_candidate import generate_corrective_action_candidates
r=generate_corrective_action_candidates(root_causes=[{"cause":"DATA_GAP","count":2}],followup_trigger="REVIEW_REQUIRED")
assert len(r)>=1 and all(x["execution_authority"]=="NONE" for x in r)
print("EI_8177_CORRECTIVE_CANDIDATE_GATE_PASS = True")