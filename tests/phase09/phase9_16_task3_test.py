from executive_recovery_authorization_authority import validate_human_recovery_authority
r=validate_human_recovery_authority(actor_role="CEO",allowed_roles=["CEO","CMO"],authorization_origin="HUMAN_MANUAL")
assert r["authority_state"]=="VALID"
print("P916_TASK_03_AUTHORITY = PASS")