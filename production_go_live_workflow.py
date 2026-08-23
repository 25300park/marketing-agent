def evaluate_business_workflow_acceptance(**checks):
    required=("ceo_command","strategy_content_work","agent_execution","qa_pass","ceo_approval","publisher_gate","publish_preparation","human_authorization","execution","verification","closure")
    failed=[k for k in required if not checks.get(k)]
    return {"workflow_acceptance":"PASS" if not failed else "BLOCKED","blocking_reasons":failed}
