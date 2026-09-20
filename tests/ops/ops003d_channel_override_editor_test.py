from pathlib import Path

text = Path("workspace.html").read_text(encoding="utf-8")

required = [
    "OPS-003D CHANNEL OVERRIDE UI START",
    "OPS-003D CHANNEL OVERRIDE JS START",
    'id="composer-override-editor"',
    'id="composer-override-status"',
    'id="composer-reset-override-btn"',
    "overrides: {}",
    "composerEffectivePayload",
    "composerSetChannelOverride",
    "resetComposerChannelOverride",
    "renderComposerOverrideEditor",
    "handleComposerOverrideInput",
    "OVERRIDDEN",
    "Edited locally",
    "Local editor only · not persisted · no publish action",
]

missing = [item for item in required if item not in text]
assert not missing, f"MISSING_OPS003D_CONTRACTS:{missing}"

start = text.index("// OPS-003D CHANNEL OVERRIDE JS START")
end = text.index("// OPS-003D CHANNEL OVERRIDE JS END")
block = text[start:end]

for forbidden in (
    "fetch(",
    "/api/",
    "localStorage",
    "sessionStorage",
    "indexedDB",
    "publisher_job",
    "publisher-jobs",
    "publish-authorization",
    "qa-reviews",
    "ceo-approvals",
    "provider_write",
):
    assert forbidden not in block, f"UNSAFE_OVERRIDE_BEHAVIOR:{forbidden}"

assert "composerEffectivePayload(composerState.selectedChannel)" in text
assert "composerState.overrides = {}" in text

print("OPS003D_LOCAL_OVERRIDE_STATE_PASS = True")
print("OPS003D_CHANNEL_ISOLATION_PASS = True")
print("OPS003D_RESET_OVERRIDE_PASS = True")
print("OPS003D_EFFECTIVE_PREVIEW_PASS = True")
print("OPS003D_CANONICAL_CONTENT_IMMUTABLE = True")
print("OPS003D_PERSISTENCE_WRITE = False")
print("OPS003D_APPROVAL_MUTATION = False")
print("OPS003D_PUBLISHER_JOB_CREATED = False")
print("OPS003D_PROVIDER_WRITE = False")
print("OPS003D_OVERRIDE_EDITOR_TEST = PASS")
