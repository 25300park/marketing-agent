from pathlib import Path

print("=== PHASE 21 TASK 16 READ-ONLY CONSOLE VISIBILITY ===")

ROOT = Path.cwd().resolve()
workspace = ROOT / "workspace.html"

from src.foundations.phase21_console_read_model import build_phase21_console_view

source = workspace.read_text(encoding="utf-8", errors="replace")

input_bundle = {
    "current_mode": "CANARY",
    "readiness": "READY",
    "authorization_state": "VALID",
    "channel_provider_eligibility": "ELIGIBLE",
    "kill_switch": "DISENGAGED",
    "canary_status": "ACTIVE",
    "latest_receipt": {"receipt_id": "r-001"},
    "audit_status": "VERIFIED",
}

view = build_phase21_console_view(input_bundle)

assert view["mode"] == "CANARY"
print("P21_16_MODE = PASS")
assert view["readiness"] == "READY"
print("P21_16_READINESS = PASS")
assert view["authorization_state"] == "VALID"
print("P21_16_AUTH = PASS")
assert view["channel_provider_eligibility"] == "ELIGIBLE"
print("P21_16_ELIGIBILITY = PASS")
assert view["kill_switch"] == "DISENGAGED"
print("P21_16_KILL_SWITCH = PASS")
assert view["canary_status"] == "ACTIVE"
print("P21_16_CANARY = PASS")
assert view["latest_receipt"]["receipt_id"] == "r-001"
print("P21_16_RECEIPT = PASS")
assert view["audit_status"] == "VERIFIED"
print("P21_16_AUDIT = PASS")

assert view["read_only"] is True
assert view["mutation_allowed"] is False
assert view["execution_authority"] == "NONE"
assert view["external_delivery"] == "NO_EXTERNAL_DELIVERY"
print("P21_16_READ_ONLY_BOUNDARY = PASS")

for forbidden in ("approve", "publish", "go_live", "enable_live", "execute", "mutation"):
    assert forbidden not in view
print("P21_16_NO_COMMAND_FIELDS = PASS")

required_markers = [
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
    '/api/phase21/live-state',
    '/api/phase21/readiness',
    '/api/phase21/authorization',
    '/api/phase21/allowlist',
    '/api/phase21/provider-capability',
    '/api/phase21/kill-switch',
    '/api/phase21/receipts',
    '/api/phase21/audit',
]

for marker in required_markers:
    assert marker in source, f"MISSING_MARKER:{marker}"
print("P21_16_CONSOLE_MARKERS = PASS")

phase21_block_start = source.find('id="phase21-readonly-panel"')
assert phase21_block_start >= 0
phase21_tail = source[phase21_block_start:]
for forbidden_transport in (
    'method: "POST"', "method: 'POST'",
    'method: "PUT"', "method: 'PUT'",
    'method: "PATCH"', "method: 'PATCH'",
    'method: "DELETE"', "method: 'DELETE'",
):
    assert forbidden_transport not in phase21_tail
print("P21_16_GET_ONLY_UI = PASS")

print("PHASE21_TASK16 = PASS")
