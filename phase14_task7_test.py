from production_security_ceo_authority import bind_ceo_authority
r=bind_ceo_authority(role="CEO",permission="CEO_APPROVE",ceo_gate_active=True)
assert r["authority_state"]=="AUTHORIZED" and r["publisher_execution_granted"] is False
print("PHASE14_TASK_07_CEO_AUTHORITY = PASS")