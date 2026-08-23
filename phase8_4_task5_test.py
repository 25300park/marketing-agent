from executive_scenario_assumptions import AssumptionRegistry
r=AssumptionRegistry();r.register("a1",{"value":1});r.register("a1",{"value":1});assert len(r.list())==1
print("EI_845_ASSUMPTION_GATE_PASS = True")