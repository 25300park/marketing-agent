from production_security_qa_authority import bind_qa_authority
r=bind_qa_authority(role="QA",permission="QA_DECIDE",qa_gate_active=True)
assert r["authority_state"]=="AUTHORIZED" and r["ceo_authority_granted"] is False
print("PHASE14_TASK_06_QA_AUTHORITY = PASS")