def build_corrective_decision_confirmation_checklist(*,authority_valid,evidence_present,rationale_present,selection_consistent,constraints_acknowledged,expected_outcome_present,followup_defined):
    vals={
        "authority_valid":bool(authority_valid),
        "evidence_present":bool(evidence_present),
        "rationale_present":bool(rationale_present),
        "selection_consistent":bool(selection_consistent),
        "constraints_acknowledged":bool(constraints_acknowledged),
        "expected_outcome_present":bool(expected_outcome_present),
        "followup_defined":bool(followup_defined),
    }
    return {**vals,"checklist_complete":all(vals.values()),"execution_authority":"NONE"}
