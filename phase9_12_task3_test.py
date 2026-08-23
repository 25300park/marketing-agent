from executive_execution_authorization_authority import validate_execution_authorization_authority
r=validate_execution_authorization_authority(actor_role="CEO",allowed_roles=["CEO","CMO"],authorization_origin="HUMAN_MANUAL")
assert r["authority_state"]=="VALID" and r["execution_performed"] is False
print("P912_TASK_03_AUTHORITY = PASS")