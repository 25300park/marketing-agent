from pathlib import Path

path = Path("workspace.html")
assert path.exists(), "workspace.html not found"
text = path.read_text(encoding="utf-8")

preconditions = [
    'id="phase23-executive-summary"',
    'data-phase23-drilldown="campaign-dashboard"',
    'data-phase23-drilldown="publishing-dashboard"',
    'data-phase23-drilldown="system-dashboard"',
    'onclick="openCampaignDashboard()"',
    'onclick="openPublishingDashboard()"',
    'onclick="openSystemDashboard()"',
]
missing_preconditions = [x for x in preconditions if x not in text]
assert not missing_preconditions, (
    "PHASE23_0E8C6_PRECONDITION_FAILED: "
    f"missing={missing_preconditions}"
)

required = [
    'data-phase23-a11y="keyboard-drilldown"',
    'function handlePhase23ExecutiveSummaryKeydown(',
    'event.key === "Enter"',
    'event.key === " "',
    'tabindex="0"',
    'role="button"',
]
missing = [x for x in required if x not in text]
assert not missing, (
    "PHASE23_0E8C6_RED: Executive Summary keyboard/accessibility contract is missing. "
    f"missing={missing}"
)

for forbidden in [
    'function openPhase23Campaign',
    'function openPhase23Publishing',
    'function openPhase23System',
    'phase23-campaign-dashboard-overlay',
    'phase23-publishing-dashboard-overlay',
    'phase23-system-dashboard-overlay',
]:
    assert forbidden not in text, (
        "PHASE23_0E8C6_SINGLE_PATH_GUARD_FAILED: "
        f"forbidden duplicate path marker={forbidden}"
    )

print("PHASE23_0E8C6_ACCESSIBILITY_TEST = PASS")
