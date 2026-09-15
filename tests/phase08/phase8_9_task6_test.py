from src.common.executive_adoption_validation_plan import build_post_adoption_validation_plan
r=build_post_adoption_validation_plan(proposal_id="p1",checks=["kpi"],success_criteria={"roas":3},observation_window="7D")
assert r["state"]=="PENDING"
print("EI_896_VALIDATION_PLAN_GATE_PASS = True")