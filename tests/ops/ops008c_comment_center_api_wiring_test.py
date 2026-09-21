from pathlib import Path

api = Path("api.py").read_text(
    encoding="utf-8",
    errors="ignore",
)

service = Path(
    "comment_center_service.py"
).read_text(
    encoding="utf-8",
    errors="ignore",
).lower()

store = Path(
    "comment_center_store.py"
).read_text(
    encoding="utf-8",
    errors="ignore",
).lower()

assert (
    "def _ops008_comment_center_service():"
    in api
)

for route in (
    "/api/comment-center/comments",
    "/classifications",
    "/reply-drafts",
    "/downstream-advisory",
):
    assert route in api

for table in (
    "comment_center_comments",
    "comment_center_classifications",
    "comment_center_reply_drafts",
    "comment_center_audit_events",
):
    assert table in store

for forbidden in (
    "requests.",
    "httpx.",
    "reply_comment(",
    "post_comment(",
    "send_comment_reply(",
    "publish_reply(",
    "create_lead(",
    "publisher_execution_engine",
    "publisher_job_service",
):
    assert forbidden not in service, forbidden

print("OPS008C_API_FACTORY_PASS = True")
print("OPS008C_API_ROUTE_SET_PASS = True")
print("OPS008C_FOUR_TABLE_STORAGE_PASS = True")
print("OPS008C_NO_PROVIDER_WRITE_DEPENDENCY_PASS = True")
print("OPS008C_NO_CRM_LEAD_CREATE_DEPENDENCY_PASS = True")
print("OPS008C_API_WIRING_TEST = PASS")
