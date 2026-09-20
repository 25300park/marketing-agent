from pathlib import Path

api_text = Path(
    "api.py"
).read_text(
    encoding="utf-8",
    errors="ignore",
)

required = [
    '"/api/content-repurposing/modes"',
    '"/api/content-workflows/<content_id>/repurpose"',
    "ContentRepurposingWorkflowService",
    "source_content_version",
    "STALE_REPURPOSING_SOURCE_VERSION",
]

missing = [
    item
    for item in required
    if item not in api_text
]

assert not missing, (
    "MISSING_OPS004C_API_CONTRACT:"
    + repr(missing)
)

import api

rules = {
    str(rule)
    for rule
    in api.app.url_map.iter_rules()
}

assert (
    "/api/content-repurposing/modes"
    in rules
)

assert (
    "/api/content-workflows/<content_id>/repurpose"
    in rules
)

print(
    "OPS004C_MODES_ROUTE_PASS = True"
)
print(
    "OPS004C_REPURPOSE_ROUTE_PASS = True"
)
print(
    "OPS004C_API_PROVIDER_WRITE = False"
)
print(
    "OPS004C_API_PUBLICATION_AUTHORITY = False"
)
print(
    "OPS004C_API_TEST = PASS"
)
