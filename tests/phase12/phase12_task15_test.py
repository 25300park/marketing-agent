from src.adapters.live_connector_enablement import evaluate_live_enablement
r=evaluate_live_enablement(global_live_enabled=False,connector_live_enabled=False,human_authorized=True,qa_pass=True,ceo_approved=True,publisher_ready=True)
assert r["live_enablement_state"]=="DISABLED"
r2=evaluate_live_enablement(global_live_enabled=True,connector_live_enabled=True,human_authorized=True,qa_pass=True,ceo_approved=True,publisher_ready=True)
assert r2["live_enablement_state"]=="LIVE_ENABLED"
print("PHASE12_TASK_15_LIVE_ENABLEMENT = PASS")