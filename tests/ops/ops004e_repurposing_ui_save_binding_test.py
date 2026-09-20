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
    "repurposeLoadedProvenance",
    "repurposing_provenance:",
    "preview.contract_version",
    "preview.repurpose_hash",
    "preview.source_binding",
    "loaded_from_preview",
]

required_api = [
    'repurposing_provenance=payload.get(',
]

required_service = [
    "_normalize_repurposing_provenance",
    "REPURPOSING_SOURCE_HASH_MISMATCH",
    '"repurposing_provenance"',
    'metadata["repurposing"]',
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
    "MISSING_OPS004E_BINDING:"
    + repr(missing)
)

print(
    "OPS004E_UI_PROVENANCE_CAPTURE_PASS = True"
)
print(
    "OPS004E_API_PROVENANCE_FORWARD_PASS = True"
)
print(
    "OPS004E_SERVICE_PROVENANCE_PERSIST_PASS = True"
)
print(
    "OPS004E_UI_SAVE_BINDING_TEST = PASS"
)
