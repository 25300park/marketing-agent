from production_go_live_runbook import evaluate_operational_runbook_readiness
r=evaluate_operational_runbook_readiness({
"startup_failure":True,"provider_outage":True,"connector_failure":True,"credential_expiry":True,"database_failure":True,"qa_backlog":True,"ceo_approval_backlog":True,"publisher_failure":True,"publish_verification_failure":True,"security_incident":True,"rollback_requirement":True
})
assert r["runbook_state"]=="READY"
print("PHASE20_TASK_15_RUNBOOK = PASS")