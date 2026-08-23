from production_acceptance_registry import build_acceptance_scenario_registry
r=build_acceptance_scenario_registry(["HAPPY_PATH","QA_REJECT","CEO_REJECT","PUBLISHER_BLOCK","HUMAN_AUTHORIZATION_MISSING","CREDENTIAL_MISSING","CONNECTOR_UNAVAILABLE","PROVIDER_FAILURE","SECURITY_DENIED","PUBLISH_VERIFICATION_FAILURE","DELIVERY_RECONCILIATION_MISMATCH"])
assert r["registry_ready"] is True and len(r["scenarios"])==11
print("PHASE17_TASK_02_SCENARIO_REGISTRY = PASS")