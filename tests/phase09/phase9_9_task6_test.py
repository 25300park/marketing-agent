from executive_corrective_console_candidate import build_corrective_action_candidate_view
r=build_corrective_action_candidate_view(candidate_id="a1",label="Change creative mix",readiness="READY_FOR_HUMAN_REVIEW",source_ref="s1")
assert r["candidate_id"]=="a1" and r["execution_authority"]=="NONE"
print("P99_TASK_06_CANDIDATE = PASS")