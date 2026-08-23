from executive_execution_preparation_authority import verify_human_decision_authority
r=verify_human_decision_authority(decision_origin="HUMAN_MANUAL",decision_maker_role="CEO",allowed_roles=["CEO","CMO"])
assert r["authority_state"]=="VALID"
print("P911_TASK_03_AUTHORITY = PASS")