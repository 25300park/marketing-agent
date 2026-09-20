from pathlib import Path

text = Path("workspace.html").read_text(encoding="utf-8")

required = [
    "OPS-003 MULTI-PLATFORM COMPOSER NAV START",
    "OPS-003 MULTI-PLATFORM COMPOSER UI START",
    "OPS-003 MULTI-PLATFORM COMPOSER JS START",
    'id="open-composer-btn"',
    'id="multi-platform-composer-overlay"',
    'id="composer-title"',
    'id="composer-body"',
    'id="composer-cta"',
    'id="composer-url"',
    'id="composer-hashtags"',
    'id="composer-channel-tabs"',
    'id="composer-preview-panel"',
    'onclick="generateMultiPlatformPreviews()"',
    '"/api/channel-content/adapt-all"',
    "READY FOR GOVERNED REVIEW",
    "QA → CEO Approval → Publisher Gate",
    "No external delivery",
    '"FACEBOOK", "INSTAGRAM", "TIKTOK", "YOUTUBE", "THREADS", "X"',
]

missing = [item for item in required if item not in text]
assert not missing, f"MISSING_COMPOSER_UI_CONTRACTS:{missing}"

start = text.index("// OPS-003 MULTI-PLATFORM COMPOSER JS START")
end = text.index("// OPS-003 MULTI-PLATFORM COMPOSER JS END")
block = text[start:end]

for forbidden in (
    "/api/publisher-jobs",
    "/api/publish-queue",
    "/api/publishing/live-confirms",
    "/api/publishing/providers/",
    "provider_write_requested: true",
    "publisher_execution_requested: true",
):
    assert forbidden not in block, f"UNSAFE_COMPOSER_CONTROL:{forbidden}"

assert block.count('fetch("/api/channel-content/adapt-all"') == 1
assert "data.handoff?.publisher_execution_requested === true" in block
assert "data.handoff?.provider_write_requested === true" in block

print("OPS003B_COMPOSER_NAV_PASS = True")
print("OPS003B_MASTER_CONTENT_FORM_PASS = True")
print("OPS003B_CHANNEL_TABS_PASS = True")
print("OPS003B_PLATFORM_PREVIEW_PASS = True")
print("OPS003B_GOVERNANCE_BANNER_PASS = True")
print("OPS003B_NO_DIRECT_PUBLISH_CONTROL = True")
print("OPS003B_PROVIDER_WRITE = False")
print("OPS003B_UI_TEST = PASS")
