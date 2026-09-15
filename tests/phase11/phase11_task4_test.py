from src.services.production_runtime_agent_service_binding import bind_existing_agent_services
r=bind_existing_agent_services(existing_agent_ids=["01_CMO","02_STRATEGY","03_DATA","04_ADS","05_CONTENT","06_COPY","07_DESIGN","08_YOUTUBE","09_QA","10_PUBLISHER"],required_agent_ids=["01_CMO","02_STRATEGY","03_DATA","04_ADS","05_CONTENT","06_COPY","07_DESIGN","08_YOUTUBE","09_QA","10_PUBLISHER"])
assert r["binding_state"]=="VALID" and r["new_agent_created"] is False
print("PHASE11_TASK_04_AGENT_BINDING = PASS")