from pathlib import Path

path = Path("workspace.html")
assert path.exists(), "workspace.html not found"

text = path.read_text(encoding="utf-8")

shell_required = [
    'id="phase23-executive-summary"',
    'data-phase23-role="executive-summary"',
    'Active Campaigns',
]
shell_missing = [item for item in shell_required if item not in text]
assert not shell_missing, (
    "PHASE23_0E8C2_PRECONDITION_FAILED: Executive Summary shell missing. "
    f"missing={shell_missing}"
)

required = [
    'data-phase23-metric="active-campaigns"',
    'data-phase23-metric="needs-attention"',
    'data-phase23-metric="awaiting-approval"',
    'data-phase23-metric="publishing-queue"',
    'data-phase23-metric="system-health"',
    'function refreshPhase23ExecutiveSummary(',
]

missing = [item for item in required if item not in text]
assert not missing, (
    "PHASE23_0E8C2_RED: Main Executive Summary read-model wiring is missing. "
    f"missing={missing}"
)

fn = text.find('function refreshPhase23ExecutiveSummary(')
assert fn >= 0

window = text[fn:fn + 5000].lower()
for forbidden in [
    'fetch(',
    'xmlhttprequest',
    'approve',
    'reject',
    'publish(',
    'set_ceo',
    'set_qa',
]:
    assert forbidden not in window, (
        "PHASE23_0E8C2_READONLY_GUARD_FAILED: "
        f"forbidden marker near executive summary wiring: {forbidden}"
    )

print("PHASE23_0E8C2_READ_MODEL_TEST = PASS")
