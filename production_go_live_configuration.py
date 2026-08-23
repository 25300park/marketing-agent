def evaluate_production_configuration_baseline(*,environment,debug,test_mode,baseline_fingerprint,current_fingerprint,live_enabled):
    drift=str(baseline_fingerprint)!=str(current_fingerprint)
    ok=(str(environment).lower()=="production" and debug is False and test_mode is False and not drift)
    return {"configuration_state":"PASS" if ok else "ATTENTION_REQUIRED","baseline_drift":drift,"live_enabled":bool(live_enabled)}
