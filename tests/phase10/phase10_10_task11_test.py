from src.orchestration.runtime_qa_output import intake_qa_output
r=intake_qa_output({"state":"PASS","score":90,"findings":[],"blocking_findings":[],"warnings":[]})
assert r["intake_state"]=="VALID"
print("P1010_TASK_11_OUTPUT = PASS")