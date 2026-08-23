def acknowledge_recovery_risk(*,severity,blast_radius,acknowledged):
    return {"severity":str(severity).upper(),"blast_radius":str(blast_radius).upper(),"risk_acknowledged":bool(acknowledged),"recovery_executed":False}
