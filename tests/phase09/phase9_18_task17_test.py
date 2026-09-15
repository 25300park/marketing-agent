from src.api.executive_recovery_closure_api import ExecutiveRecoveryClosureAPI
api=ExecutiveRecoveryClosureAPI({"closures":[]})
r=api.record_closure({"closure_id":"cl1","recovery_execution_id":"rx1","recovery_state":"SUCCEEDED","verification_state":"RECOVERY_VERIFIED","executive_decision":"CLOSE","decision_origin":"HUMAN_MANUAL","signed_by_role":"CEO","evidence_refs":["e1"]})
assert r["ok"] is True and r["data"]["immutable"] is True
assert not hasattr(api,"auto_close") and not hasattr(api,"retry") and not hasattr(api,"rollback")
print("P918_TASK_17_API = PASS")