from executive_archive_knowledge_index import build_archive_knowledge_index
r=build_archive_knowledge_index([{"knowledge_id":"k1","lesson_type":"SUCCESS_PATTERN","summary":"roas improved","applicability_scope":"campaign","evidence_refs":["b","a","a"]}])
assert r[0]["evidence_refs"]==["a","b"]
print("EI_8122_INDEX_GATE_PASS = True")