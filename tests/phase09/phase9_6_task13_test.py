from executive_decision_prep_console_checklist import build_decision_preparation_checklist
r=build_decision_preparation_checklist(evidence_ready=True,assumptions_reviewed=True,conflicts_reviewed=True,alternatives_present=True,risk_present=True,expected_outcome_present=True)
assert r["checklist_complete"] is True and r["decision_authority"]=="NONE"
print("P96_TASK_13_CHECKLIST = PASS")