from pathlib import Path

path = Path("workspace.html")
assert path.exists(), "workspace.html not found"
text = path.read_text(encoding="utf-8")

# Preconditions from 0E8C-1/2/3.
preconditions = [
    'id="phase23-executive-summary"',
    'function refreshPhase23ExecutiveSummary(',
    'data-phase23-metric="active-campaigns"',
    'data-phase23-metric="needs-attention"',
    'data-phase23-metric="awaiting-approval"',
    'data-phase23-metric="publishing-queue"',
    'data-phase23-metric="system-health"',
    'data-phase23-drilldown="campaign-dashboard"',
    'data-phase23-drilldown="publishing-dashboard"',
    'data-phase23-drilldown="system-dashboard"',
]
missing_preconditions = [x for x in preconditions if x not in text]
assert not missing_preconditions, (
    "PHASE23_0E8C4_PRECONDITION_FAILED: "
    f"missing={missing_preconditions}"
)

# New contract: the read-only summary exposes deterministic read-state/freshness
# metadata after refresh. This is presentation/read-state only.
required = [
    'data-phase23-read-state="',
    'data-phase23-last-refreshed="',
    'root.setAttribute("data-phase23-read-state", "READY")',
    'root.setAttribute("data-phase23-last-refreshed"',
]
missing = [x for x in required if x not in text]
assert not missing, (
    "PHASE23_0E8C4_RED: Executive Summary read-state/freshness contract is missing. "
    f"missing={missing}"
)

# Read-only guard.
fn = text.find('function refreshPhase23ExecutiveSummary(')
assert fn >= 0
window = text[fn:fn + 6000].lower()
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
        "PHASE23_0E8C4_READONLY_GUARD_FAILED: "
        f"forbidden marker near read-state wiring: {forbidden}"
    )

print("PHASE23_0E8C4_READ_STATE_TEST = PASS")
