from pathlib import Path

text = Path("workspace.html").read_text(encoding="utf-8", errors="replace")

required_phase21 = [
    'id="phase21-readonly-panel"',
    'data-phase21-readonly="true"',
    'Phase 21',
    'Current Mode',
    'Readiness',
    'Authorization',
    'Channel / Provider Eligibility',
    'Kill Switch',
    'Canary Status',
    'Latest Receipt',
    'Audit Status',
]

required_phase22 = [
    'id="phase22-controlled-real-delivery"',
    'data-phase22-mode="CANARY"',
    'data-execution-authority="NONE"',
    'Phase 22 Controlled Real Delivery',
    'Execution authority: NONE',
]

missing_p21 = [token for token in required_phase21 if token not in text]
missing_p22 = [token for token in required_phase22 if token not in text]

assert not missing_p21 and not missing_p22, (
    "PHASE23_0E7E_RED: Phase21/22 read-only contracts are missing. "
    f"missing_phase21={missing_p21}; missing_phase22={missing_p22}"
)

lowered = text.lower()
for forbidden in [
    "enable live",
    "auto publish",
    "qa bypass",
    "ceo bypass",
    "approval bypass",
    "auto-clear kill",
]:
    assert forbidden not in lowered, (
        f"PHASE23_0E7E_RED: forbidden authority-elevation UI marker present: {forbidden}"
    )

print("PHASE23_0E7E_READONLY_CONTRACT_TEST = PASS")
