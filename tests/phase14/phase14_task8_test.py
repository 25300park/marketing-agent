from production_security_publisher_authority import bind_publisher_authority
r=bind_publisher_authority(role="PUBLISHER",permission="PUBLISH_GATE",publisher_gate_active=True)
assert r["authority_state"]=="AUTHORIZED" and r["human_authorization_bypass"] is False
print("PHASE14_TASK_08_PUBLISHER_AUTHORITY = PASS")