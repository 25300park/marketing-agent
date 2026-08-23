def evaluate_configuration_readiness(*,config_present,config_valid,production_mode,live_enabled_default_false,secret_values_embedded):
    ok=all((config_present,config_valid,production_mode,live_enabled_default_false)) and secret_values_embedded is False
    return {"configuration_state":"PASS" if ok else "BLOCKED","live_enabled_default_false":bool(live_enabled_default_false),"secret_values_embedded":bool(secret_values_embedded)}
