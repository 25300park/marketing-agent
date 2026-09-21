import json

from governance_coordination_service import GovernanceCoordinationService

result = GovernanceCoordinationService().build_decision_queue(
    comments={
        "items": [{
            "comment_id": "COM-PRIVATE",
            "state": "PENDING",
            "comment_text": "DO NOT LEAK",
            "author_ref": "PRIVATE-AUTHOR",
            "email": "private@example.com",
            "phone": "09170000000",
        }],
    },
    lead_candidates={
        "items": [{
            "candidate_id": "LEAD-PRIVATE",
            "state": "PENDING_REVIEW",
            "author_ref": "PRIVATE-AUTHOR",
            "email": "private@example.com",
            "phone": "09170000000",
        }],
    },
)

serialized = json.dumps(result, sort_keys=True)

for forbidden in (
    "DO NOT LEAK",
    "PRIVATE-AUTHOR",
    "private@example.com",
    "09170000000",
    "comment_text",
    "author_ref",
):
    assert forbidden not in serialized

assert all(
    value is False
    for value in result["authority"].values()
)

print("OPS011C_RAW_COMMENT_PRIVACY_PASS = True")
print("OPS011C_AUTHOR_REF_PRIVACY_PASS = True")
print("OPS011C_PII_PRIVACY_PASS = True")
print("OPS011C_COORDINATOR_AUTHORITY_STOP_PASS = True")
print("OPS011C_GOVERNANCE_PRIVACY_TEST = PASS")
