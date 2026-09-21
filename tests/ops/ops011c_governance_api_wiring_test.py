from pathlib import Path

text = Path("api.py").read_text(
    encoding="utf-8",
    errors="ignore",
)

start = text.index("# OPS-011 GOVERNANCE COORDINATION API START")
end = text.index("# OPS-011 GOVERNANCE COORDINATION API END")
block = text[start:end]

assert "'/api/governance/decision-queue'" in block
assert "methods=['GET']" in block
assert "_ops011_call_canonical_get" in block

for forbidden in (
    "sqlite3",
    ".execute(",
    "requests.",
    "http://",
    "https://",
):
    assert forbidden not in block

assert '"actions_executed_by_queue": False' in block

print("OPS011C_QUEUE_GET_ROUTE_PASS = True")
print("OPS011C_CANONICAL_GET_REUSE_PASS = True")
print("OPS011C_NO_DIRECT_DB_ACCESS_PASS = True")
print("OPS011C_NO_EXTERNAL_NETWORK_PASS = True")
print("OPS011C_NO_QUEUE_ACTION_EXECUTION_PASS = True")
print("OPS011C_GOVERNANCE_API_WIRING_TEST = PASS")
