def classify_attention_requirement(**checks):
    state=str(checks.get("verification_state") or "UNKNOWN").upper()
    risk=str(checks.get("residual_risk") or "UNKNOWN").upper()
    attention=(state!="VERIFIED" or not checks.get("lineage_valid") or bool(checks.get("residual_mismatch")) or risk in ("MEDIUM","HIGH","UNKNOWN") or not checks.get("evidence_complete") or not checks.get("external_resource_consistent"))
    return {"attention_required":attention,"closure_state":"ATTENTION_REQUIRED" if attention else "CLOSURE_READY"}
