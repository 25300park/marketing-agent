from operations_console_executive import build_executive_overview
r=build_executive_overview(system_health="HEALTHY",active_campaigns=3,agent_available_count=10,pending_qa=1,pending_ceo=2,publisher_ready=1,runtime_attention=0,open_incidents=0,connector_health="HEALTHY",production_readiness="READY")
assert r["overview_state"]=="READY" and r["source_of_truth"]=="CANONICAL_READ_MODELS"
print("PHASE16_TASK_03_EXECUTIVE = PASS")