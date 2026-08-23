def build_recovery_recommendation(*,options,preferred,reason):
    opts=[str(x).upper() for x in (options or [])]; p=str(preferred or "").upper()
    path=p if p in opts else ("ESCALATE_TO_HUMAN" if opts else "NO_ACTION_REQUIRED")
    return {"recommended_path":path,"reason":str(reason),"auto_recovery":False}
