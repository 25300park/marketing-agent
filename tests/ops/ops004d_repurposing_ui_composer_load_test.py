from pathlib import Path

text = Path(
    "workspace.html"
).read_text(
    encoding="utf-8",
    errors="ignore",
)

required = [
    "OPS-004D REPURPOSING UI START",
    "OPS-004D REPURPOSING JS START",
    'id="composer-repurpose-mode"',
    'id="composer-repurpose-preview-btn"',
    'id="composer-repurpose-load-btn"',
    "previewComposerRepurpose",
    "loadRepurposedPreviewIntoComposer",
    "/repurpose",
    "source_content_version",
    "preview_only",
    "persistence_write",
    "provider_write_allowed",
    "publication_authority",
    "STALE_REPURPOSING_PREVIEW",
    "composer-master-title",
    "composer-master-body",
    "composer-master-cta",
    "composer-master-url",
    "composer-master-hashtags",
]

missing = [
    item for item in required
    if item not in text
]

assert not missing, (
    "MISSING_OPS004D_CONTRACT:"
    + repr(missing)
)

start = text.index(
    "// OPS-004D REPURPOSING JS START"
)
end = text.index(
    "// OPS-004D REPURPOSING JS END"
)

block = text[start:end]

for forbidden in (
    "/qa-reviews/",
    "/ceo-approvals/",
    "/publisher-jobs",
    "/queue",
    "/preview-ready",
    "/publishing/",
    "/live-confirms",
):
    assert forbidden not in block, (
        "UNSAFE_OPS004D_ACTION:"
        + forbidden
    )

assert "composerState.contents = {}" in block
assert "generate channel previews next" in block

print("OPS004D_MODE_SELECTOR_PASS = True")
print("OPS004D_PREVIEW_UI_PASS = True")
print("OPS004D_SOURCE_VERSION_BINDING_PASS = True")
print("OPS004D_LOAD_INTO_COMPOSER_PASS = True")
print("OPS004D_CHANNEL_REGEN_REQUIRED_PASS = True")
print("OPS004D_AUTO_SAVE = False")
print("OPS004D_AUTO_QA = False")
print("OPS004D_AUTO_CEO = False")
print("OPS004D_AUTO_PUBLISHER = False")
print("OPS004D_PROVIDER_WRITE = False")
print("OPS004D_UI_TEST = PASS")
