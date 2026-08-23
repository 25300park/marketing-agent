def assess_residual_mismatch(**checks):
    required=("target_match","channel_match","payload_match","resource_identity_match","metadata_match","provider_status_consistent")
    failed=[k for k in required if not checks.get(k)]
    return {"residual_mismatch":bool(failed),"mismatch_findings":failed}
