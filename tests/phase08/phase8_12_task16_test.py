from src.foundations.executive_governance_knowledge_read_model import build_governance_knowledge_read_model
r=build_governance_knowledge_read_model([{"knowledge_id":"k1","rank":1,"applicability":"APPLICABLE","conflict_state":"NONE"}])
assert r["summary"]["total_matches"]==1 and r["summary"]["applicable"]==1
print("EI_81216_READ_MODEL_GATE_PASS = True")