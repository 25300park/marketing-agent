def assess_reopen_or_escalation(*,closure_eligible,resolution_class,residual_risk):
    r=str(resolution_class).upper(); risk=str(residual_risk).upper()
    required=(not closure_eligible) or r in ("UNRESOLVED","PARTIALLY_RESOLVED","ESCALATION_REQUIRED") or risk in ("HIGH","CRITICAL")
    return {"reopen_or_escalation_required":required,"auto_decision":False}
