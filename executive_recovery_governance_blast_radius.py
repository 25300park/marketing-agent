def assess_recovery_blast_radius(*,affected_refs,external_effect):
    refs=list(affected_refs or [])
    if external_effect: b="EXTERNAL"
    elif len(refs)>1: b="MULTI_TARGET"
    elif refs and str(refs[0]).startswith("campaign:"): b="CAMPAIGN_ONLY"
    elif refs: b="SINGLE_TARGET"
    else: b="UNKNOWN"
    return {"blast_radius":b,"affected_refs":sorted(set(refs))}
