from pathlib import Path

text = Path("workspace.html").read_text(encoding="utf-8", errors="replace")

for token in (
    'id="phase23-operations-staging-root"',
    'id="phase23-operations-workspace"',
    'id="phase23-default-workspace"',
    'id="phase23-workspace-navigation"',
    'showPhase23OperationsWorkspace',
    'showPhase23DefaultWorkspace',
):
    assert token not in text, f"PHASE23_0E6_RED: temporary scaffold still present: {token}"

required = (
    'openCampaignDashboard()',
    'id="campaign-dashboard-overlay"',
    'openPublishingDashboard()',
    'id="publishing-dashboard-overlay"',
    'openSystemDashboard()',
    'id="system-dashboard-overlay"',
)
for token in required:
    assert token in text, f"PHASE23_0E6_RED: canonical overlay path missing: {token}"

print("PHASE23_0E6_CLEANUP_TEST = PASS")
