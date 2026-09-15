from src.foundations.executive_policy_adoption_contracts import *
assert POLICY_ADOPTION_VERSION=="EXECUTIVE_POLICY_ADOPTION_READINESS/v1"
assert "READY_FOR_MANUAL_ROLLOUT" in ADOPTION_STATES and "READY" in READINESS_STATES
print("EI_891_CONTRACT_GATE_PASS = True")