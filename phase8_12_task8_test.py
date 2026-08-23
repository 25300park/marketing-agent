from executive_knowledge_conflict_detection import detect_knowledge_conflict
r=detect_knowledge_conflict([{"applicability_scope":"campaign","direction":"UP"},{"applicability_scope":"campaign","direction":"DOWN"}])
assert r["conflict_state"]=="CONFLICT"
print("EI_8128_CONFLICT_GATE_PASS = True")