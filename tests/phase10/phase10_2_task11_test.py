from src.adapters.runtime_agent_safety_policy_adapter import bind_existing_safety_policy
r=bind_existing_safety_policy(agent_id="AGENT.CONTENT",safety_policy_ref="existing-content-safety")
assert r["binding_state"]=="VALID" and r["new_policy_created"] is False
print("P102_TASK_11_SAFETY_POLICY = PASS")