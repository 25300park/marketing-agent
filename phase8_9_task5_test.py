from executive_adoption_owner import assign_manual_owner
r=assign_manual_owner(proposal_id="p1",owner_role="CEO",backup_role="CMO")
assert r["authority"]=="MANUAL_EXECUTION_ONLY"
print("EI_895_OWNER_GATE_PASS = True")