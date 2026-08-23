from executive_decision_relationships import evaluate_relationship
assert evaluate_relationship(primary_name="roas",primary_delta=-1,secondary_name="cpl",secondary_delta=1)["relationship"]=="DIVERGENT"
print("EI_835_RELATIONSHIP_GATE_PASS = True")