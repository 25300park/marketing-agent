from executive_advisory_console_confidence import build_advisory_confidence_view
r=build_advisory_confidence_view(confidence=.91,confidence_state="HIGH")
assert r["confidence"]==.91 and r["confidence_state"]=="HIGH"
print("P94_TASK_05_CONFIDENCE = PASS")