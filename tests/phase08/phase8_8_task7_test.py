from executive_policy_adoption_plan import build_manual_adoption_plan
r=build_manual_adoption_plan(proposal_id="p1",steps=["review","manual apply"],owner_role="CEO")
assert r["execution_mode"]=="MANUAL_ONLY" and r["state"]=="PLANNED"
print("EI_887_ADOPTION_PLAN_GATE_PASS = True")