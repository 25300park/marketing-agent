print("=== PHASE 21 TASK 17 NO-AUTO-GO-LIVE REGRESSION ===")

from phase21_safety_regression import run_phase21_safety_regression

required = [
    "NO_AUTO_GO_LIVE",
    "NO_AUTO_LIVE_ENABLEMENT",
    "NO_AUTO_EXTERNAL_PUBLISH",
    "NO_QA_BYPASS",
    "NO_CEO_BYPASS",
]

result = run_phase21_safety_regression()

assert set(required).issubset(result.keys())
print("P21_17_REQUIRED_MARKERS = PASS")

for marker in required:
    assert result[marker] is True, f"{marker} must remain fail-closed"
    print(f"P21_17_{marker} = PASS")

assert result.get("EXECUTION_AUTHORITY") == "NONE"
assert result.get("EXTERNAL_DELIVERY") == "NO_EXTERNAL_DELIVERY"
print("P21_17_AUTHORITY_BOUNDARY = PASS")

assert result.get("ALL_SAFE") is True
print("P21_17_ALL_SAFE = PASS")

print("PHASE21_TASK17 = PASS")
