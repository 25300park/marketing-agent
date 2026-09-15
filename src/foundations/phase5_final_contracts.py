from __future__ import annotations

PHASE5_FINAL_GATE_VERSION = "PHASE5_FINAL_GATE/v1"
FINAL_GATE_IDS = ("FG-01", "FG-02", "FG-03", "FG-04", "FG-05", "FG-06", "FG-07", "FG-08")
FINAL_GATE_STATES = ("PASS", "FAIL", "BLOCKED")
FINAL_READINESS_STATES = ("NOT_READY", "VALIDATING", "READY", "BLOCKED", "FAILED")

GATE_NAMES = {
    "FG-01": "FUNCTIONAL_INTEGRITY",
    "FG-02": "DATA_INTEGRITY",
    "FG-03": "AUTHORITY_INTEGRITY",
    "FG-04": "SAFETY_INTEGRITY",
    "FG-05": "REGRESSION_INTEGRITY",
    "FG-06": "RUNTIME_INTEGRITY",
    "FG-07": "UI_API_INTEGRITY",
    "FG-08": "OPERATIONAL_READINESS",
}

EXPECTED_PHASE5_VERSIONS = {
    "cost_roi_contracts.py": "COST_ROI_INTELLIGENCE/v1",
    "recommendation_contracts.py": "MARKETING_RECOMMENDATION/v1",
    "optimization_contracts.py": "GOVERNED_OPTIMIZATION/v1",
    "intelligence_dashboard_contracts.py": "MARKETING_INTELLIGENCE_DASHBOARD/v1",
}

PHASE5_CORE_TEST_MARKERS = {
    "phase5_1_test.py": "PHASE5_1_MARKETING_INTELLIGENCE_FOUNDATION_PASS",
    "phase5_2_test.py": "PHASE5_2_CAMPAIGN_PERFORMANCE_ANALYTICS_PASS",
    "phase5_3_test.py": "PHASE5_3_CHANNEL_INTELLIGENCE_PASS",
    "phase5_4_test.py": "PHASE5_4_CONTENT_INTELLIGENCE_PASS",
    "phase5_5_test.py": "PHASE5_5_LEAD_CONVERSION_INTELLIGENCE_PASS",
    "phase5_6_test.py": "PHASE5_6_COST_ROI_INTELLIGENCE_PASS",
    "phase5_7_test.py": "PHASE5_7_RECOMMENDATION_ENGINE_PASS",
    "phase5_8_test.py": "PHASE5_8_GOVERNED_OPTIMIZATION_LOOP_PASS",
    "phase5_9_test.py": "PHASE5_9_INTELLIGENCE_DASHBOARD_PASS",
}

PHASE5_SOURCE_FILES = (
    "marketing_intelligence_contracts.py", "marketing_intelligence_store.py", "marketing_intelligence_service.py",
    "campaign_performance_contracts.py", "campaign_performance_store.py", "campaign_performance_service.py",
    "channel_intelligence_contracts.py", "channel_intelligence_store.py", "channel_intelligence_service.py",
    "content_intelligence_contracts.py", "content_intelligence_store.py", "content_intelligence_service.py",
    "lead_conversion_contracts.py", "lead_conversion_store.py", "lead_conversion_service.py",
    "cost_roi_contracts.py", "cost_roi_store.py", "cost_roi_service.py", "cost_roi_comparator.py",
    "recommendation_contracts.py", "recommendation_store.py", "recommendation_service.py", "recommendation_rules.py", "recommendation_comparator.py",
    "optimization_contracts.py", "optimization_store.py", "optimization_service.py", "optimization_authority.py", "optimization_executor.py", "optimization_verifier.py",
    "intelligence_dashboard_contracts.py", "intelligence_dashboard_store.py", "intelligence_dashboard_aggregator.py", "intelligence_dashboard_service.py",
)

FORBIDDEN_EXTERNAL_TOKENS = (
    "graph.facebook.com", "api.telegram.org", "googleads", "google ads", "tiktok ads",
)
FORBIDDEN_PII_IDENTIFIERS = (
    "customer_name", "phone_number", "email_address", "crm_notes", "personal_message", "lead_identity",
)
FORBIDDEN_SECRET_IDENTIFIERS = (
    "authorization_bearer", "private_key", "access_token=", "refresh_token=", "api_key=", "password=",
)
FORBIDDEN_UI_ACTIONS = (
    "Auto Optimize", "Optimize All", "Force Execute", "Skip Approval", "Bypass CEO", "Increase Budget Now",
)
REQUIRED_UI_LABELS = (
    "MARKETING INTELLIGENCE", "SIMULATED INTERNAL INTELLIGENCE", "NO AUTOMATIC ACTIONS",
    "GOVERNED OPTIMIZATION", "HUMAN APPROVAL REQUIRED", "INTERNAL-ONLY MVP",
)
