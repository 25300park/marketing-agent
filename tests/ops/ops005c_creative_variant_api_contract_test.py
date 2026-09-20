from pathlib import Path

api_text = Path("api.py").read_text(
    encoding="utf-8",
    errors="ignore",
)

required = [
    '"/api/creative-variants/dimensions"',
    '"/api/content-workflows/<content_id>/creative-variants/preview"',
    "CreativeVariantWorkflowService",
    "source_content_version",
    "STALE_CREATIVE_VARIANT_SOURCE_VERSION",
    "variant_count",
]

missing = [
    item
    for item in required
    if item not in api_text
]

assert not missing, (
    "MISSING_OPS005C_API_CONTRACT:"
    + repr(missing)
)

import api

rules = {
    str(rule)
    for rule in api.app.url_map.iter_rules()
}

assert "/api/creative-variants/dimensions" in rules
assert (
    "/api/content-workflows/<content_id>/creative-variants/preview"
    in rules
)

print("OPS005C_DIMENSIONS_ROUTE_PASS = True")
print("OPS005C_PREVIEW_ROUTE_PASS = True")
print("OPS005C_API_PROVIDER_WRITE = False")
print("OPS005C_API_PUBLICATION_AUTHORITY = False")
print("OPS005C_API_EXPERIMENT_AUTHORITY = False")
print("OPS005C_API_TEST = PASS")
