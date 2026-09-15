from src.ops.executive_scenario_console_evidence_quality import build_evidence_quality_view
r=build_evidence_quality_view(quality_state="HIGH",confidence=.92,evidence_refs=["e2","e1","e1"])
assert r["quality_state"]=="HIGH" and r["evidence_refs"]==["e1","e2"]
print("P95_TASK_10_EVIDENCE_QUALITY = PASS")