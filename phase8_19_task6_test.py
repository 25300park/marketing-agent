from executive_corrective_governance_authority import validate_corrective_human_authority
assert validate_corrective_human_authority(actor_role="CEO",allowed_roles=["CEO","CMO"],execution_authority="NONE")["authority_state"]=="VALID"
assert validate_corrective_human_authority(actor_role="BOT",allowed_roles=["CEO"],execution_authority="NONE")["authority_state"]=="BLOCKED"
print("EI_8196_AUTHORITY_GATE_PASS = True")