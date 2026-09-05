from pathlib import Path

path = Path("workspace.html")
assert path.exists(), "workspace.html not found"
text = path.read_text(encoding="utf-8")

preconditions = [
    'id="phase23-executive-summary"',
    'data-phase23-read-state="INITIAL"',
    'data-phase23-a11y="keyboard-drilldown"',
    'aria-label="Open Campaign Dashboard"',
]
missing_preconditions = [x for x in preconditions if x not in text]
assert not missing_preconditions, (
    "PHASE23_0E8D1_PRECONDITION_FAILED: "
    f"missing={missing_preconditions}"
)

required = [
    'id="phase23-recent-activity"',
    'data-phase23-role="recent-activity"',
    'Recent Activity',
    'data-phase23-activity-state="',
    'function refreshPhase23RecentActivity(',
]
missing = [x for x in required if x not in text]
assert not missing, (
    "PHASE23_0E8D1_RED: Main Console Recent Activity/Event Feed is missing. "
    f"missing={missing}"
)

fn = text.find('function refreshPhase23RecentActivity(')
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
        "PHASE23_0E8D1_READONLY_GUARD_FAILED: "
        f"forbidden marker near activity feed wiring: {forbidden}"
    )

print("PHASE23_0E8D1_RECENT_ACTIVITY_TEST = PASS")
