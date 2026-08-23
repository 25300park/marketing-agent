def evaluate_production_safety_gate(**checks):
    required=("no_new_agent","no_duplicate_runtime","no_duplicate_queue","no_duplicate_approval","no_authorization_bypass","no_qa_bypass","no_ceo_bypass","no_publisher_bypass","no_auto_external_publish","no_auto_external_delivery","no_provider_change","no_model_change","no_budget_change","no_secret_persistence","no_secret_mutation")
    failed=[k for k in required if not checks.get(k)]
    return {"safety_gate_state":"PASS" if not failed else "BLOCKED","failed_boundaries":failed}
