from copy import deepcopy
from executive_dashboard_alert_feed import build_critical_alert_feed
from executive_dashboard_decision_queue import build_pending_decision_queue
from executive_dashboard_advisory_queue import build_advisory_priority_queue
from executive_dashboard_outcome_queue import build_outcome_review_queue
from executive_dashboard_corrective_queue import build_corrective_action_queue

def aggregate_executive_dashboard(source):
    src=deepcopy(source or {})
    return {
        "company_health":deepcopy(src.get("company_health",{})),
        "marketing_health":deepcopy(src.get("marketing_health",{})),
        "campaign_health":deepcopy(src.get("campaign_health",{})),
        "lead_quality":deepcopy(src.get("lead_quality",{})),
        "financial_efficiency":deepcopy(src.get("financial_efficiency",{})),
        "alerts":build_critical_alert_feed(src.get("alerts",[])),
        "decisions":build_pending_decision_queue(src.get("decisions",[])),
        "advisories":build_advisory_priority_queue(src.get("advisories",[])),
        "outcomes":build_outcome_review_queue(src.get("outcomes",[])),
        "corrective":build_corrective_action_queue(src.get("corrective",[])),
        "governance":deepcopy(src.get("governance",{})),
        "evidence_freshness":deepcopy(src.get("evidence_freshness",{})),
        "source_mode":"READ_ONLY",
        "recalculation_performed":False,
    }
