from pathlib import Path

text = Path("workspace.html").read_text(
    encoding="utf-8",
    errors="ignore",
)

assert 'data-ops011-governance-queue="READ_MODEL_ONLY"' in text
assert "OPS011_GOVERNANCE_COORDINATION_CONTRACT_V1" in text
assert "/api/governance/decision-queue" in text

start = text.index(
    "<!-- OPS-011 GOVERNANCE DECISION QUEUE SCRIPT START -->"
)
end = text.index(
    "<!-- OPS-011 GOVERNANCE DECISION QUEUE SCRIPT END -->"
)
block = text[start:end].lower()

assert 'method: "get"' in block

for forbidden in (
    'method: "post"',
    'method: "patch"',
    'method: "delete"',
    "/approve",
    "/reject",
    "/execute",
    "/reply-drafts",
    "/reviews",
):
    assert forbidden not in block

for field in (
    "ops011-governance-domain-filter",
    "ops011-governance-status-filter",
    "ops011-governance-role-filter",
    "ops011-governance-body",
):
    assert field in text

print("OPS011C_GOVERNANCE_QUEUE_UI_PRESENT_PASS = True")
print("OPS011C_GOVERNANCE_QUEUE_FILTERS_PASS = True")
print("OPS011C_GOVERNANCE_QUEUE_GET_ONLY_PASS = True")
print("OPS011C_GOVERNANCE_UI_WIRING_TEST = PASS")
