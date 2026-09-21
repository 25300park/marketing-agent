from pathlib import Path

text = Path("workspace.html").read_text(
    encoding="utf-8",
    errors="ignore",
)

start = text.index("<!-- OPS-010 UNIFIED CONSOLE SCRIPT START -->")
end = text.index("<!-- OPS-010 UNIFIED CONSOLE SCRIPT END -->")
block = text[start:end]

for endpoint in (
    "/api/marketing-intelligence/metrics",
    "/feedback-loop",
    "/api/comment-center/comments",
    "/api/comment-lead-candidates",
):
    assert endpoint in block

assert "/feedback-loop/run" not in block

for forbidden in (
    "/reviews",
    "/lead-candidate",
    "/reply-drafts",
    "/approve",
    "/reject",
    "/execute",
):
    assert forbidden not in block

assert 'method: "GET"' in block

print("OPS010C_PERFORMANCE_READ_WIRING_PASS = True")
print("OPS010C_FEEDBACK_ADVISORY_READ_ONLY_PASS = True")
print("OPS010C_COMMENT_CENTER_READ_WIRING_PASS = True")
print("OPS010C_LEAD_CANDIDATE_READ_WIRING_PASS = True")
print("OPS010C_NO_RECENT_SURFACE_WRITE_ROUTE_PASS = True")
print("OPS010C_RECENT_SURFACES_WIRING_TEST = PASS")
