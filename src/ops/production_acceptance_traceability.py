REQUIRED_LINEAGE=("command_id","work_request_id","dispatch_id","execution_context_id","runtime_result_id","qa_record_id","ceo_approval_id","publisher_gate_id","publish_preparation_id","publish_authorization_id","publish_execution_id","publish_verification_id","delivery_reconciliation_id","closure_id")
def evaluate_console_audit_traceability(*,lineage,audit_complete,console_visible,evidence_refs):
    missing=[k for k in REQUIRED_LINEAGE if not (lineage or {}).get(k)]
    ok=(not missing and audit_complete and console_visible and bool(evidence_refs))
    return {"traceability_state":"PASS" if ok else "FAIL","lineage_complete":not missing,"missing_lineage":missing}
