from pathlib import Path

text = Path("workspace.html").read_text(
    encoding="utf-8"
)

required = [
    "OPS-003K QA RESULT / CEO HANDOFF UI START",
    "OPS-003K QA RESULT / CEO HANDOFF JS START",
    'id="composer-run-qa-btn"',
    'id="composer-create-ceo-approval-btn"',
    'id="composer-qa-result-panel"',
    "runComposerQaReview",
    "createComposerCeoApproval",
    "composerNormalizeQaDecision",
    'composerState.qaStatus !== "PASS"',
    "/api/qa-reviews/${encodeURIComponent(reviewId)}/run",
    "/api/qa-reviews/${encodeURIComponent(reviewId)}/ceo-approvals",
    "CEO Approval object created · decision not made",
]

missing = [
    item for item in required
    if item not in text
]

assert not missing, (
    "MISSING_OPS003K_CONTRACTS:"
    + repr(missing)
)

start = text.index(
    "// OPS-003K QA RESULT / CEO HANDOFF JS START"
)
end = text.index(
    "// OPS-003K QA RESULT / CEO HANDOFF JS END"
)

block = text[start:end]

for forbidden in (
    "/approve",
    "/reject",
    "/revoke",
    "/publisher-jobs",
    "/publishing/",
    "provider_write_requested",
    "publisher_execution_requested",
):
    assert forbidden not in block, (
        "UNSAFE_OPS003K_CONTROL:"
        + forbidden
    )

assert (
    'composerState.qaStatus !== "PASS"'
    in block
)
assert (
    "approval_id:" in block
    and "actor:" in block
)

print("OPS003K_QA_RUN_UI_PASS = True")
print("OPS003K_QA_RESULT_RENDER_PASS = True")
print("OPS003K_CEO_HANDOFF_REQUIRES_QA_PASS = True")
print("OPS003K_PENDING_APPROVAL_ONLY = True")
print("OPS003K_CEO_DECISION_EXECUTED = False")
print("OPS003K_PUBLISHER_JOB_CREATED = False")
print("OPS003K_PROVIDER_WRITE = False")
print("OPS003K_UI_TEST = PASS")
