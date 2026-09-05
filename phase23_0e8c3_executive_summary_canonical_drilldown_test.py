from pathlib import Path

path = Path("workspace.html")
assert path.exists(), "workspace.html not found"
text = path.read_text(encoding="utf-8")

# Preconditions from 0E8C-1/2.
required_preconditions = [
    'id="phase23-executive-summary"',
    'data-phase23-metric="active-campaigns"',
    'data-phase23-metric="publishing-queue"',
    'data-phase23-metric="system-health"',
    'function refreshPhase23ExecutiveSummary(',
]
missing_preconditions = [x for x in required_preconditions if x not in text]
assert not missing_preconditions, (
    "PHASE23_0E8C3_PRECONDITION_FAILED: "
    f"missing={missing_preconditions}"
)

# Canonical existing handlers must remain authoritative.
canonical_handlers = [
    'openCampaignDashboard()',
    'openPublishingDashboard()',
    'openSystemDashboard()',
]
missing_handlers = [x for x in canonical_handlers if x not in text]
assert not missing_handlers, (
    "PHASE23_0E8C3_CANONICAL_HANDLER_PRECONDITION_FAILED: "
    f"missing={missing_handlers}"
)

# New contract: Executive Summary exposes read-only drill-down controls
# that reuse the existing canonical dashboard handlers.
required = [
    'data-phase23-drilldown="campaign-dashboard"',
    'data-phase23-drilldown="publishing-dashboard"',
    'data-phase23-drilldown="system-dashboard"',
    'onclick="openCampaignDashboard()"',
    'onclick="openPublishingDashboard()"',
    'onclick="openSystemDashboard()"',
]
missing = [x for x in required if x not in text]
assert not missing, (
    "PHASE23_0E8C3_RED: Executive Summary canonical drill-down wiring is missing. "
    f"missing={missing}"
)

# Guard: do not create duplicate Phase23-specific dashboard openers.
for forbidden in [
    'function openPhase23Campaign',
    'function openPhase23Publishing',
    'function openPhase23System',
    'phase23-campaign-dashboard-overlay',
    'phase23-publishing-dashboard-overlay',
    'phase23-system-dashboard-overlay',
]:
    assert forbidden not in text, (
        "PHASE23_0E8C3_SINGLE_PATH_GUARD_FAILED: "
        f"forbidden duplicate path marker={forbidden}"
    )

print("PHASE23_0E8C3_CANONICAL_DRILLDOWN_TEST = PASS")
