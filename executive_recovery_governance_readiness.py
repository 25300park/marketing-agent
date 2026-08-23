def build_recovery_decision_readiness(*,classified,severity_assessed,recoverability_assessed,options_present,evidence_present,human_review_required):
    ready=all([classified,severity_assessed,recoverability_assessed,options_present,evidence_present,human_review_required])
    return {"readiness":"READY_FOR_HUMAN_REVIEW" if ready else "INCOMPLETE"}
