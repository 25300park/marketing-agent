from executive_corrective_decision_console_authority import validate_corrective_decision_authority
r=validate_corrective_decision_authority(actor_role="CEO",allowed_roles=["CEO","CMO"],decision_origin="HUMAN_MANUAL")
assert r["authority_state"]=="VALID"
print("P910_TASK_03_AUTHORITY = PASS")