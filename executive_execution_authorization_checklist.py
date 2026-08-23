def build_human_authorization_checklist(**checks):
    expected=("ready_preparation","authority_valid","target_confirmed","parameters_confirmed","constraints_confirmed","dependencies_confirmed","preconditions_confirmed","impact_acknowledged","rollback_confirmed","evidence_present")
    vals={k:bool(checks.get(k)) for k in expected}
    return {**vals,"checklist_complete":all(vals.values()),"execution_performed":False}
