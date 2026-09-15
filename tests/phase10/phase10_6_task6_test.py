from src.services.runtime_controlled_dispatch_service_resolver import resolve_existing_service
r=resolve_existing_service(agent_id="AGENT.CONTENT",service_ref="content_service")
assert r["resolved"] is True
print("P106_TASK_06_SERVICE_RESOLVER = PASS")