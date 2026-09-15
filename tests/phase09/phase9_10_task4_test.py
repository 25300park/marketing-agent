from executive_corrective_decision_console_selected_candidate import build_selected_corrective_candidate_view
r=build_selected_corrective_candidate_view(candidate_id="a1",label="Change creative mix",selected=True)
assert r["selected"] is True and r["execution_authority"]=="NONE"
print("P910_TASK_04_SELECTED = PASS")