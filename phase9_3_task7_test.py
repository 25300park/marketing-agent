from executive_kpi_console_confidence import build_kpi_confidence_view
r=build_kpi_confidence_view(confidence=.91,confidence_state="HIGH")
assert r["confidence"]==.91 and r["confidence_state"]=="HIGH"
print("P93_TASK_07_CONFIDENCE = PASS")