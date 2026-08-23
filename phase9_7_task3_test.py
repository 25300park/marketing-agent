from executive_human_decision_console_authority import build_decision_authority_view
r=build_decision_authority_view(actor_role="CEO",allowed_roles=["CEO","CMO"],decision_origin="HUMAN_MANUAL")
assert r["authority_state"]=="VALID" and r["decision_origin"]=="HUMAN_MANUAL"
print("P97_TASK_03_AUTHORITY = PASS")