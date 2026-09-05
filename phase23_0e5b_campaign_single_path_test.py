from pathlib import Path
import re

text = Path("workspace.html").read_text(encoding="utf-8", errors="replace")

controls = []
for m in re.finditer(r'<(button|a)\b[^>]*>[\s\S]*?</\1>', text, re.I):
    block = m.group(0)
    if re.search(r'\bCampaign\b', block, re.I):
        opening = re.match(r'<(button|a)\b([^>]*)>', block, re.I | re.S)
        attrs = opening.group(2) if opening else ""
        onclick = re.search(r'onclick\s*=\s*["\']([^"\']+)["\']', attrs, re.I)
        controls.append(onclick.group(1).strip() if onclick else None)

assert len(controls) == 1, (
    "PHASE23_0E5B: expected exactly one user-facing Campaign control; "
    f"found={len(controls)} handlers={controls}"
)

assert controls[0] == "openCampaignDashboard()", (
    "PHASE23_0E5B: Campaign canonical handler drifted; "
    f"actual={controls[0]!r}"
)

assert not any(
    handler and "showPhase23OperationsWorkspace" in handler
    for handler in controls
), "PHASE23_0E5B: Campaign must not bind to phase23 operations workspace"

assert re.search(
    r'function\s+openCampaignDashboard\s*\([^)]*\)\s*\{[\s\S]*?campaign-dashboard-overlay',
    text,
    re.I,
), "PHASE23_0E5B: openCampaignDashboard no longer targets campaign-dashboard-overlay"

assert re.search(
    r'function\s+closeCampaignDashboard\s*\([^)]*\)\s*\{[\s\S]*?campaign-dashboard-overlay',
    text,
    re.I,
), "PHASE23_0E5B: closeCampaignDashboard no longer targets campaign-dashboard-overlay"

print("PHASE23_0E5B_CAMPAIGN_SINGLE_PATH_TEST = PASS")
print("CAMPAIGN_CONTROL_COUNT = 1")
print("CAMPAIGN_CANONICAL_HANDLER = openCampaignDashboard()")
print("CAMPAIGN_CANONICAL_TARGET = campaign-dashboard-overlay")
print("CAMPAIGN_PHASE23_WORKSPACE_BINDING = False")
