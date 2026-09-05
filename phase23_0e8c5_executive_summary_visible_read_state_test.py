from pathlib import Path

path = Path("workspace.html")
assert path.exists(), "workspace.html not found"
text = path.read_text(encoding="utf-8")

preconditions = [
    'id="phase23-executive-summary"',
    'data-phase23-read-state="INITIAL"',
    'data-phase23-last-refreshed=""',
    'root.setAttribute("data-phase23-read-state", "READY")',
    'root.setAttribute("data-phase23-last-refreshed"',
]
missing_preconditions = [x for x in preconditions if x not in text]
assert not missing_preconditions, (
    "PHASE23_0E8C5_PRECONDITION_FAILED: "
    f"missing={missing_preconditions}"
)

required = [
    'data-phase23-role="executive-summary-read-status"',
    'data-phase23-role="executive-summary-last-refreshed"',
    'Read state',
    'Last refreshed',
    'readStatus.textContent = "READY"',
    'lastRefreshed.textContent = refreshedAt',
    'const refreshedAt = new Date().toISOString()',
]
missing = [x for x in required if x not in text]
assert not missing, (
    "PHASE23_0E8C5_RED: Visible Executive Summary read-state presentation is missing. "
    f"missing={missing}"
)

fn = text.find('function refreshPhase23ExecutiveSummary(')
assert fn >= 0
window = text[fn:fn + 7000].lower()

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
        "PHASE23_0E8C5_READONLY_GUARD_FAILED: "
        f"forbidden marker near visible read-state wiring: {forbidden}"
    )

print("PHASE23_0E8C5_VISIBLE_READ_STATE_TEST = PASS")
