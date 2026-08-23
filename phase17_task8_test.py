from production_acceptance_publisher import evaluate_publisher_gate_scenario
r=evaluate_publisher_gate_scenario(publisher_gate_id="pg1",publisher_ready=True,qa_pass=True,ceo_approved=True)
assert r["acceptance_state"]=="PASS" and r["publisher_state"]=="PUBLISHER_READY"
print("PHASE17_TASK_08_PUBLISHER = PASS")