from executive_policy_rollback_plan import build_rollback_plan
assert build_rollback_plan(proposal_id="p1",rollback_steps=["restore"],trigger_conditions=["failure"])["rollback_state"]=="DEFINED"
assert build_rollback_plan(proposal_id="p1",rollback_steps=[],trigger_conditions=[])["rollback_state"]=="INCOMPLETE"
print("EI_888_ROLLBACK_GATE_PASS = True")