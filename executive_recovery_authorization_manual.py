def bind_manual_intervention(*,recovery_path,manual_intervention_required):
    ok=str(recovery_path or "").upper()=="MANUAL_INTERVENTION" and bool(manual_intervention_required)
    return {"manual_intervention_bound":ok,"recovery_executed":False}
