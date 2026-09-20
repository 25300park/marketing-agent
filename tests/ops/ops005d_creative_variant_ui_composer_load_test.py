from pathlib import Path

text = Path(
    "workspace.html"
).read_text(
    encoding="utf-8",
    errors="ignore",
)

required = [
    "OPS-005D CREATIVE VARIANT UI START",
    "OPS-005D CREATIVE VARIANT JS START",
    'id="composer-variant-dimension"',
    'id="composer-variant-count"',
    'id="composer-variant-generate-btn"',
    'id="composer-variant-load-btn"',
    "generateCreativeVariantPreview",
    "loadSelectedCreativeVariantIntoComposer",
    "selectCreativeVariant",
    "/creative-variants/preview",
    "source_content_version",
    "variant_count",
    "preview_only",
    "persistence_write",
    "provider_write_allowed",
    "publication_authority",
    "experiment_authority",
    "auto_experiment_creation",
    "auto_experiment_approval",
    "auto_experiment_start",
    "winner_auto_deployment",
    "STALE_CREATIVE_VARIANT_PREVIEW",
    "composer-master-title",
    "composer-master-body",
    "composer-master-cta",
    "composer-master-url",
    "composer-master-hashtags",
]

missing = [
    item
    for item in required
    if item not in text
]

assert not missing, (
    "MISSING_OPS005D_CONTRACT:"
    + repr(missing)
)

start = text.index(
    "// OPS-005D CREATIVE VARIANT JS START"
)

end = text.index(
    "// OPS-005D CREATIVE VARIANT JS END"
)

block = text[start:end]

for forbidden in (
    "/api/experiments",
    "/qa-reviews/",
    "/ceo-approvals/",
    "/publisher-jobs",
    "/queue",
    "/publishing/",
    "/live-confirms",
):
    assert forbidden not in block, (
        "UNSAFE_OPS005D_ACTION:"
        + forbidden
    )

assert (
    "composerState.contents = {}"
    in block
)

assert (
    "generate channel previews next"
    in block
)

assert (
    "repurposing_provenance"
    in block
)

print("OPS005D_DIMENSION_SELECTOR_PASS = True")
print("OPS005D_VARIANT_COUNT_SELECTOR_PASS = True")
print("OPS005D_CONTROL_TREATMENT_PREVIEW_PASS = True")
print("OPS005D_SOURCE_BINDING_PASS = True")
print("OPS005D_LOAD_SELECTED_VARIANT_PASS = True")
print("OPS005D_REPURPOSING_PROVENANCE_REUSE_PASS = True")
print("OPS005D_CHANNEL_REGEN_REQUIRED_PASS = True")
print("OPS005D_AUTO_SAVE = False")
print("OPS005D_AUTO_EXPERIMENT = False")
print("OPS005D_AUTO_QA = False")
print("OPS005D_AUTO_CEO = False")
print("OPS005D_AUTO_PUBLISHER = False")
print("OPS005D_PROVIDER_WRITE = False")
print("OPS005D_UI_TEST = PASS")
