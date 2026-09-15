from src.foundations.production_runtime_configuration import build_production_runtime_configuration
r=build_production_runtime_configuration(environment="production",runtime_mode="CONTROLLED",live_external_publish=False,live_external_delivery=False,provider_change_allowed=False,model_change_allowed=False,budget_change_allowed=False)
assert r["configuration_state"]=="VALID" and r["immutable"] is True
print("PHASE11_TASK_02_CONFIGURATION = PASS")