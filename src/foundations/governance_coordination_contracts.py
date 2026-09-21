OPS011_GOVERNANCE_COORDINATION_CONTRACT_VERSION = (
    "OPS011_GOVERNANCE_COORDINATION_CONTRACT_V1"
)

GOVERNANCE_QUEUE_DOMAINS = (
    "QA_REVIEW",
    "CEO_APPROVAL",
    "PUBLISHER_JOB",
    "OPTIMIZATION_APPROVAL",
    "COMMENT_REVIEW",
    "LEAD_CANDIDATE_REVIEW",
)

GOVERNANCE_QUEUE_REQUIRED_FIELDS = (
    "decision_id",
    "domain",
    "source_ref",
    "status",
    "required_role",
    "available_actions",
    "evidence_refs",
    "created_at",
    "updated_at",
)

CANONICAL_SOURCE_PATHS = {
    "CAMPAIGN_DASHBOARD": "/api/campaign-dashboard",
    "OPTIMIZATION_DASHBOARD":
        "/api/marketing-intelligence/dashboard/optimizations",
    "COMMENT_CENTER": "/api/comment-center/comments",
    "LEAD_CANDIDATES": "/api/comment-lead-candidates",
}

GOVERNANCE_COORDINATION_AUTHORITY = {
    "owns_domain_state": False,
    "direct_db_mutation": False,
    "direct_state_mutation": False,
    "direct_connector_call": False,
    "direct_secret_access": False,
    "cross_role_authority": False,
    "human_authority_bypass": False,
    "auto_approval": False,
    "auto_publish": False,
    "auto_optimization": False,
    "auto_comment_reply": False,
    "auto_crm_promotion": False,
}
