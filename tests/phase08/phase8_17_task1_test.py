from src.foundations.executive_decision_review_contracts import *
assert DECISION_REVIEW_VERSION=="EXECUTIVE_DECISION_REVIEW_CORRECTIVE_ACTION/v1"
assert "OPEN" in REVIEW_STATES and "READY" in READINESS_STATES
print("EI_8171_CONTRACT_GATE_PASS = True")