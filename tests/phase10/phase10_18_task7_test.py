from src.orchestration.runtime_operations_publisher import integrate_publisher_state
r=integrate_publisher_state(publisher_gate_record_id="pg1",publisher_state="PUBLISH_READY")
assert r["publisher_state"]=="PUBLISH_READY"
print("P1018_TASK_07_PUBLISHER = PASS")