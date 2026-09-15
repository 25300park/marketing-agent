from src.common.executive_decision_authority_validation import validate_human_decision_authority
assert validate_human_decision_authority(actor_role="CEO",allowed_roles=["CEO","CMO"],execution_authority="NONE")["authority_state"]=="VALID"
assert validate_human_decision_authority(actor_role="BOT",allowed_roles=["CEO"],execution_authority="NONE")["authority_state"]=="BLOCKED"
print("EI_8155_AUTHORITY_GATE_PASS = True")