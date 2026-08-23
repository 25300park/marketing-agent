def build_decision_preparation_checklist(*,evidence_ready,assumptions_reviewed,conflicts_reviewed,alternatives_present,risk_present,expected_outcome_present):
    values={
        "evidence_ready":bool(evidence_ready),
        "assumptions_reviewed":bool(assumptions_reviewed),
        "conflicts_reviewed":bool(conflicts_reviewed),
        "alternatives_present":bool(alternatives_present),
        "risk_present":bool(risk_present),
        "expected_outcome_present":bool(expected_outcome_present),
    }
    return {**values,"checklist_complete":all(values.values()),"decision_authority":"NONE","execution_authority":"NONE"}
