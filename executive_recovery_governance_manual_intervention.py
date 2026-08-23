def assess_manual_intervention_requirement(*,recoverability,severity):
    needed=str(recoverability).upper()=="MANUAL_ONLY" or str(severity).upper()=="CRITICAL"
    return {"manual_intervention_required":needed}
