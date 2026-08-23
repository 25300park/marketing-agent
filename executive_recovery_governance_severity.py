def classify_recovery_severity(*,blast_radius,customer_impact,data_integrity_risk):
    b=str(blast_radius or "UNKNOWN").upper()
    if data_integrity_risk: s="CRITICAL"
    elif customer_impact: s="WARNING"
    elif b in ("MULTI_CAMPAIGN","SYSTEM_WIDE","EXTERNAL"): s="WARNING"
    elif b=="CAMPAIGN_ONLY": s="WATCH"
    else: s="INFO"
    return {"severity":s}
