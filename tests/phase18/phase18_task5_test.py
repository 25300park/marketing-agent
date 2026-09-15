from src.foundations.production_release_configuration import evaluate_configuration_readiness
r=evaluate_configuration_readiness(config_present=True,config_valid=True,production_mode=True,live_enabled_default_false=True,secret_values_embedded=False)
assert r["configuration_state"]=="PASS"
print("PHASE18_TASK_05_CONFIGURATION = PASS")