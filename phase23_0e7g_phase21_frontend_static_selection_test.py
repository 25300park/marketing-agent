from pathlib import Path

src = Path("phase21_verify.py").read_text(encoding="utf-8", errors="replace")

# Final verifier must not indiscriminately execute every historical RED/intermediate
# workspace test. Phase23 RED tests are development evidence, not final regression contracts.
assert 'p.name.startswith("phase23_") and p.name.endswith("_red_test.py")' in src, (
    "PHASE23_0E7G_RED: phase21_verify.py does not exclude superseded "
    "Phase23 *_red_test.py files from FRONTEND_STATIC auto-discovery"
)

# The normal Phase21 Task16 fallback/contract must remain intact.
assert 'phase21_task16_test.py' in src, (
    "PHASE23_0E7G_RED: Phase21 Task16 console contract fallback missing"
)

print("PHASE23_0E7G_SELECTION_TEST = PASS")
