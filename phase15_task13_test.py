from production_operations_recovery_packet import build_recovery_preparation_packet
r=build_recovery_preparation_packet(incident_id="i1",failure_type="CONNECTOR_DELIVERY_FAILURE",severity="HIGH",affected_component="WORDPRESS",recommended_recovery_type="RECONNECT",required_preconditions=["credential_valid"],required_authority="OPERATOR",evidence_refs=["e1"],retry_allowed=False,restart_allowed=False,reconnect_allowed=True)
assert r["packet_state"]=="READY" and r["human_approval_required"] is True
print("PHASE15_TASK_13_RECOVERY_PACKET = PASS")