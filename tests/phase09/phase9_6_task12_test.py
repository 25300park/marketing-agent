from executive_decision_prep_console_gaps import build_missing_evidence_view
r=build_missing_evidence_view([{"gap_id":"g2","severity":"WARNING"},{"gap_id":"g1","severity":"CRITICAL"}])
assert r[0]["gap_id"]=="g1"
print("P96_TASK_12_GAPS = PASS")