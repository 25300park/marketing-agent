from src.foundations.executive_policy_outcome_contracts import *
assert POLICY_OUTCOME_VERSION=="EXECUTIVE_POLICY_ADOPTION_OUTCOME/v1"
assert "ROLLED_BACK" in OUTCOME_STATES and "READY_TO_CLOSE" in CLOSURE_STATES
print("EI_8101_CONTRACT_GATE_PASS = True")