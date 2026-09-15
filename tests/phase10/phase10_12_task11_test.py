from src.adapters.runtime_publisher_gate_adapter import ExistingPublisherGateAdapter
a=ExistingPublisherGateAdapter({"publisher_gate_service":lambda packet:{"state":"PUBLISH_READY","blocking_findings":[],"warnings":[],"evidence_refs":["e1"]}})
r=a.evaluate(service_ref="publisher_gate_service",packet={"preview_only":True,"external_delivery_allowed":False})
assert r["state"]=="PUBLISH_READY" and r["external_publish_performed"] is False
print("P1012_TASK_11_GATE_ADAPTER = PASS")