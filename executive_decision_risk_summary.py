RISK_SUMMARY_VERSION = "EXECUTIVE_DECISION_RISK_SUMMARY/v1"
ORDER={"UNKNOWN":0,"LOW":1,"MEDIUM":2,"HIGH":3,"CRITICAL":4}

def build_decision_risk_summary(risks):
    rows=list(risks or [])
    if not rows:
        return {"highest_risk":"UNKNOWN","risk_count":0}
    levels=[str(x.get("risk_level") or "UNKNOWN").upper() for x in rows]
    highest=max(levels,key=lambda x:ORDER.get(x,0))
    return {"highest_risk":highest,"risk_count":len(rows)}
