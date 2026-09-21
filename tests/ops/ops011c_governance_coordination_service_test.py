from governance_coordination_service import GovernanceCoordinationService

result = GovernanceCoordinationService().build_decision_queue(
    campaign_dashboard={
        "qa_reviews": [{"review_id": "QA-1", "status": "PENDING"}],
        "ceo_approvals": [{"approval_id": "CEO-1", "status": "PENDING"}],
        "publisher_jobs": [{"job_id": "PUB-1", "status": "READY"}],
    },
    optimization_dashboard={
        "items": [{
            "optimization_id": "OPT-1",
            "status": "AWAITING_APPROVAL",
            "required_authority": "CEO",
        }],
    },
    comments={
        "items": [{"comment_id": "COM-1", "state": "PENDING"}],
    },
    lead_candidates={
        "items": [{"candidate_id": "LEAD-1", "state": "PENDING_REVIEW"}],
    },
)

assert result["ok"] is True
assert result["mode"] == "READ_MODEL_COORDINATION_ONLY"
assert result["queue"]["count"] == 6
assert {
    item["domain"] for item in result["queue"]["items"]
} == {
    "QA_REVIEW",
    "CEO_APPROVAL",
    "PUBLISHER_JOB",
    "OPTIMIZATION_APPROVAL",
    "COMMENT_REVIEW",
    "LEAD_CANDIDATE_REVIEW",
}

for item in result["queue"]["items"]:
    assert item["decision_id"].startswith("GOV-")
    assert item["source_ref"]
    assert isinstance(item["available_actions"], list)
    assert isinstance(item["evidence_refs"], list)

print("OPS011C_SIX_DOMAIN_NORMALIZATION_PASS = True")
print("OPS011C_REQUIRED_FIELDS_PASS = True")
print("OPS011C_COORDINATION_SERVICE_TEST = PASS")
