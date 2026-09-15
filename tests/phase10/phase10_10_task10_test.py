from src.orchestration.runtime_qa_invocation import ExistingQAInvocationAdapter
inv=ExistingQAInvocationAdapter({"qa_service":lambda packet:{"state":"PASS","score":95,"findings":[],"blocking_findings":[],"warnings":[],"evidence_refs":["qe1"]}})
r=inv.invoke(service_ref="qa_service",packet={"mock_only":True,"external_delivery_allowed":False})
assert r["state"]=="PASS" and r["new_qa_engine_created"] is False
print("P1010_TASK_10_INVOCATION = PASS")