RISK_REVIEW_VERSION = "EXECUTIVE_RISK_MATERIALIZATION_REVIEW/v1"

def review_risk_materialization(risks):
    rows=list(risks or [])
    count=sum(1 for x in rows if x.get("materialized") is True)
    if count >= 2:
        state="ESCALATION_REQUIRED"
    elif count == 1:
        state="REVIEW_REQUIRED"
    else:
        state="CLEAR"
    return {"risk_review_state":state,"materialized_count":count,"total_count":len(rows)}
