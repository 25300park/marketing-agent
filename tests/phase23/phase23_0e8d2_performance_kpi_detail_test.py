from pathlib import Path

path = Path("workspace.html")
assert path.exists(), "workspace.html not found"
text = path.read_text(encoding="utf-8")

preconditions = [
    'id="phase23-executive-summary"',
    'id="phase23-recent-activity"',
    'data-phase23-role="recent-activity"',
    'function refreshPhase23RecentActivity(',
]
missing_preconditions = [x for x in preconditions if x not in text]
assert not missing_preconditions, (
    "PHASE23_0E8D2_PRECONDITION_FAILED: "
    f"missing={missing_preconditions}"
)

required = [
    'id="phase23-performance-kpi"',
    'data-phase23-role="performance-kpi"',
    'Performance / KPI',
    'data-phase23-kpi-state="',
    'function refreshPhase23PerformanceKpi(',
]
missing = [x for x in required if x not in text]
assert not missing, (
    "PHASE23_0E8D2_RED: Main Console Performance/KPI Detail is missing. "
    f"missing={missing}"
)

fn = text.find('function refreshPhase23PerformanceKpi(')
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
        "PHASE23_0E8D2_READONLY_GUARD_FAILED: "
        f"forbidden marker near KPI wiring: {forbidden}"
    )

print("PHASE23_0E8D2_PERFORMANCE_KPI_TEST = PASS")
