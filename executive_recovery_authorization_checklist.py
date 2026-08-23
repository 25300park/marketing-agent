def build_recovery_authorization_checklist(**checks):
    expected=("authority_valid","path_selected","evidence_present","target_locked","parameters_locked","preconditions_valid","dependencies_valid","risk_acknowledged")
    vals={k:bool(checks.get(k)) for k in expected}
    return {**vals,"checklist_complete":all(vals.values()),"recovery_executed":False}
