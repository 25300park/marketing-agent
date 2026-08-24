# -*- coding: utf-8 -*-
from pathlib import Path


def require(condition, marker):
    if not condition:
        raise AssertionError(marker)
    print(marker, "= PASS")


root = Path(__file__).parent

html = (root / "workspace.html").read_text(
    encoding="utf-8"
)

# workspace.html owns the active browser JavaScript.
# workspace.js is legacy/reference-only and is not loaded by the root page.
_start_marker = "// TRACK 4-E-5B PHASE4B COMPLETED CAMPAIGN RUNTIME START"
_end_marker = "// TRACK 4-E-5B PHASE4B COMPLETED CAMPAIGN RUNTIME END"

if _start_marker in html and _end_marker in html:
    runtime_js = html.split(_start_marker, 1)[1].split(_end_marker, 1)[0]
else:
    runtime_js = ""

print("=== TRACK 4-E-4 UI WIRING CONTRACT ===")

# Existing HTML targets must remain the wiring destination.
require(
    'id="phase4b-campaign-operations"' in html,
    "PHASE4E4_OPERATIONS_DOM_PRESENT",
)

require(
    'id="phase4b-campaign-detail"' in html,
    "PHASE4E4_DETAIL_DOM_PRESENT",
)

require(
    'id="phase4b-channel-plan"' in html,
    "PHASE4E4_CHANNEL_PLAN_DOM_PRESENT",
)

require(
    'id="phase4b-campaign-summary"' in html,
    "PHASE4E4_SUMMARY_DOM_PRESENT",
)

# New read-only API wiring.
require(
    "/operations" in runtime_js
    and "loadPhase4bOperations" in runtime_js,
    "PHASE4E4_OPERATIONS_FETCH_PRESENT",
)

require(
    "/summary" in runtime_js
    and "loadPhase4bSummary" in runtime_js,
    "PHASE4E4_SUMMARY_FETCH_PRESENT",
)

# Runtime renderer.
require(
    "renderPhase4bCampaignRuntime" in runtime_js,
    "PHASE4E4_RUNTIME_RENDERER_PRESENT",
)

for target_id in [
    "phase4b-campaign-operations",
    "phase4b-campaign-detail",
    "phase4b-channel-plan",
    "phase4b-campaign-summary",
]:
    require(
        target_id in runtime_js,
        "PHASE4E4_DOM_BINDING_"
        + target_id.upper().replace("-", "_"),
    )

# Required safety/runtime information must be represented.
for token in [
    "NO_EXTERNAL_DELIVERY",
    "MOCK_PUBLISHED",
    "COMPLETED",
    "mock_publish_results",
    "participating_agents",
]:
    require(
        token in runtime_js,
        "PHASE4E4_RUNTIME_TOKEN_"
        + token.upper(),
    )

# UI remains read-only: no Phase 4B publish or approval command added.
for forbidden in [
    "/final-approve",
    "/brief-approve",
    "/mock-publish",
    "/control/",
]:
    require(
        forbidden not in runtime_js,
        "PHASE4E4_NO_WRITE_COMMAND_"
        + forbidden.upper()
        .replace("/", "_")
        .replace("-", "_"),
    )

print("PHASE4E4_UI_WIRING_CONTRACT = PASS")
