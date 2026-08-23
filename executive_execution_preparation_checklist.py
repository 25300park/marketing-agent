def build_execution_safety_checklist(**checks):
    expected=("approved_decision","target_valid","parameters_valid","constraints_valid","dependencies_valid","preconditions_valid","impact_preview_present","rollback_prepared","evidence_present")
    vals={k:bool(checks.get(k)) for k in expected}
    return {**vals,"checklist_complete":all(vals.values()),"execution_authority":"NONE","execution_authorized":False}
