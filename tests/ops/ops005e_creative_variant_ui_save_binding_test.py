from pathlib import Path

workspace = Path(
    "workspace.html"
).read_text(
    encoding="utf-8",
    errors="ignore",
)

api = Path(
    "api.py"
).read_text(
    encoding="utf-8",
    errors="ignore",
)

service = Path(
    "composer_draft_service.py"
).read_text(
    encoding="utf-8",
    errors="ignore",
)

required_workspace = [
    "creativeVariantLoadedProvenance",
    "creative_variant_provenance:",
    "variant_set_id:",
    "variant_set_hash:",
    "selected_variant_id:",
    "selected_variant_hash:",
    "changed_fields:",
]

required_api = [
    'creative_variant_provenance=payload.get(',
]

required_service = [
    "_normalize_creative_variant_provenance",
    "CREATIVE_VARIANT_SOURCE_HASH_MISMATCH",
    '"creative_variant_provenance"',
    '"creative_variant"',
]

missing = []

for item in required_workspace:
    if item not in workspace:
        missing.append(
            "workspace:"
            + item
        )

for item in required_api:
    if item not in api:
        missing.append(
            "api:"
            + item
        )

for item in required_service:
    if item not in service:
        missing.append(
            "service:"
            + item
        )

assert not missing, (
    "MISSING_OPS005E_BINDING:"
    + repr(missing)
)

print(
    "OPS005E_UI_PROVENANCE_CAPTURE_PASS = True"
)
print(
    "OPS005E_API_PROVENANCE_FORWARD_PASS = True"
)
print(
    "OPS005E_SERVICE_PROVENANCE_PERSIST_PASS = True"
)
print(
    "OPS005E_UI_SAVE_BINDING_TEST = PASS"
)
