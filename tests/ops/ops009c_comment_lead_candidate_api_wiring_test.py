from pathlib import Path

api = Path("api.py").read_text(
    encoding="utf-8",
    errors="ignore",
)

service = Path(
    "comment_lead_candidate_service.py"
).read_text(
    encoding="utf-8",
    errors="ignore",
).lower()

store = Path(
    "comment_lead_candidate_store.py"
).read_text(
    encoding="utf-8",
    errors="ignore",
).lower()

assert (
    "def _ops009_comment_lead_candidate_service():"
    in api
)

for route in (
    "/api/comment-lead-candidates",
    "/lead-candidate",
    "/reviews",
    "/promotion-readiness",
):
    assert route in api

for table in (
    "comment_lead_candidates",
    "comment_lead_candidate_reviews",
    "comment_lead_candidate_audit_events",
):
    assert table in store

for forbidden in (
    "requests.",
    "httpx.",
    "urllib.request",
    "create_lead(",
    "upsert_lead(",
    "attribution_service",
    "audience_lead_quality_service",
    "lead_conversion_service",
):
    assert forbidden not in service, forbidden

print("OPS009C_API_FACTORY_PASS = True")
print("OPS009C_API_ROUTE_SET_PASS = True")
print("OPS009C_THREE_TABLE_STORAGE_PASS = True")
print("OPS009C_NO_CRM_CREATE_DEPENDENCY_PASS = True")
print("OPS009C_NO_ATTRIBUTION_WRITE_DEPENDENCY_PASS = True")
print("OPS009C_NO_LEAD_QUALITY_EVALUATION_DEPENDENCY_PASS = True")
print("OPS009C_API_WIRING_TEST = PASS")
