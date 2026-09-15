from executive_governance_knowledge_entry import build_governance_knowledge_entry
r=build_governance_knowledge_entry(knowledge_id="k1",lesson_type="SUCCESS_PATTERN",summary="x",applicability_scope="campaign-review",evidence_refs=["b","a","a"])
assert r["knowledge_state"]=="CANDIDATE" and r["evidence_refs"]==["a","b"]
print("EI_8116_KNOWLEDGE_ENTRY_GATE_PASS = True")