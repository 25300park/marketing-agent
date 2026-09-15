from src.orchestration.runtime_controlled_dispatch_invoker import ExistingAgentInvocationAdapter
inv=ExistingAgentInvocationAdapter({"content_service":lambda payload:{"accepted":True,"started":True,"result":"ok"}})
r=inv.invoke(service_ref="content_service",payload={"mock_only":True,"external_delivery_allowed":False})
assert r["accepted"] is True and r["new_agent_engine_created"] is False
print("P106_TASK_11_INVOKER = PASS")