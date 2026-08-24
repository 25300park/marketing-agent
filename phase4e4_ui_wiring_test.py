# -*- coding: utf-8 -*-
from pathlib import Path


def require(condition, marker):
    if not condition:
        raise AssertionError(marker)
    print(marker, "= PASS")


root = Path(__file__).parent

js = (root / "workspace.js").read_text(
    encoding="utf-8"
)

html = (root / "workspace.html").read_text(
    encoding="utf-8"
)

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
    "/operations" in js
    and "loadPhase4bOperations" in js,
    "PHASE4E4_OPERATIONS_FETCH_PRESENT",
)

require(
    "/summary" in js
    and "loadPhase4bSummary" in js,
    "PHASE4E4_SUMMARY_FETCH_PRESENT",
)

# Runtime renderer.
require(
    "renderPhase4bCampaignRuntime" in js,
    "PHASE4E4_RUNTIME_RENDERER_PRESENT",
)

for target_id in [
    "phase4b-campaign-operations",
    "phase4b-campaign-detail",
    "phase4b-channel-plan",
    "phase4b-campaign-summary",
]:
    require(
        target_id in js,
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
        token in js,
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
        forbidden not in js,
        "PHASE4E4_NO_WRITE_COMMAND_"
        + forbidden.upper()
        .replace("/", "_")
        .replace("-", "_"),
    )

print("PHASE4E4_UI_WIRING_CONTRACT = PASS")
