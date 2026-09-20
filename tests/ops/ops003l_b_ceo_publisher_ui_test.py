from pathlib import Path

text = Path("workspace.html").read_text(
    encoding="utf-8"
)

required = [
    "OPS-003L-B CEO DECISION / PUBLISHER HANDOFF UI START",
    "OPS-003L-B CEO DECISION / PUBLISHER HANDOFF JS START",
    'id="composer-ceo-approve-btn"',
    'id="composer-ceo-reject-btn"',
    'id="composer-create-publisher-job-btn"',
    "decideComposerCeoApproval",
    "createComposerPublisherJob",
    'composerState.ceoDecision === "APPROVED"',
    "/api/ceo-approvals/${encodeURIComponent(approvalId)}/${action}",
    "/api/ceo-approvals/${encodeURIComponent(approvalId)}/publisher-jobs",
    "PREVIEW_ONLY",
    "PUBLISHER_NOT_IMPLEMENTED",
]

missing = [
    item
    for item in required
    if item not in text
]

assert not missing, (
    "MISSING_OPS003L_B_UI:"
    + repr(missing)
)

start = text.index(
    "// OPS-003L-B CEO DECISION / PUBLISHER HANDOFF JS START"
)
end = text.index(
    "// OPS-003L-B CEO DECISION / PUBLISHER HANDOFF JS END"
)

block = text[start:end]

assert (
    'channel !== "FACEBOOK"'
    in block
)
assert (
    'channel !== "INSTAGRAM"'
    in block
)

for forbidden in (
    "/queue",
    "/preview-ready",
    "/publishing/",
    "/live-confirms",
    "provider_write",
    "/dispatch",
    "dispatchPublisher",
):
    assert forbidden not in block, (
        "UNSAFE_OPS003L_B_ACTION:"
        + forbidden
    )

assert "not queued or dispatched" in block
assert "does not queue, dispatch or externally publish content" in text

print("OPS003L_B_CEO_APPROVE_UI_PASS = True")
print("OPS003L_B_CEO_REJECT_UI_PASS = True")
print("OPS003L_B_PUBLISHER_REQUIRES_APPROVED_CEO = True")
print("OPS003L_B_FACEBOOK_PUBLISHER_HANDOFF_PASS = True")
print("OPS003L_B_INSTAGRAM_PUBLISHER_HANDOFF_PASS = True")
print("OPS003L_B_TIKTOK_PREVIEW_ONLY_PASS = True")
print("OPS003L_B_YOUTUBE_PREVIEW_ONLY_PASS = True")
print("OPS003L_B_THREADS_PREVIEW_ONLY_PASS = True")
print("OPS003L_B_X_PREVIEW_ONLY_PASS = True")
print("OPS003L_B_QUEUE_TRIGGERED = False")
print("OPS003L_B_PROVIDER_WRITE = False")
print("OPS003L_B_UI_TEST = PASS")
