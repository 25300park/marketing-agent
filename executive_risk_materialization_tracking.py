RISK_TRACKING_VERSION = "EXECUTIVE_RISK_MATERIALIZATION_TRACKING/v1"

def track_risk_materialization(risks):
    rows=list(risks or [])
    materialized=sum(1 for x in rows if x.get("materialized") is True)
    state="MATERIALIZED" if materialized else "NONE"
    return {"risk_state":state,"materialized_count":materialized,"total_risks":len(rows)}
