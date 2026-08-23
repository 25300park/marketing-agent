def build_recovery_options(*,retry_eligible,rollback_eligible,manual_intervention_required):
    opts=[]
    if retry_eligible: opts.append("RETRY_CANDIDATE")
    if rollback_eligible: opts.append("ROLLBACK_CANDIDATE")
    if manual_intervention_required: opts.append("MANUAL_INTERVENTION_REQUIRED")
    if not opts: opts.append("ESCALATE_TO_HUMAN")
    return {"options":opts}
