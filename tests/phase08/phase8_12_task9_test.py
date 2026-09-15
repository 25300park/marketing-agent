from executive_knowledge_ranking import rank_knowledge_cases
r=rank_knowledge_cases([{"knowledge_id":"a","similarity_score":.8,"confidence":.9,"effectiveness":"EFFECTIVE"},{"knowledge_id":"b","similarity_score":.8,"confidence":.9,"effectiveness":"PARTIAL"}])
assert r[0]["knowledge_id"]=="a" and r[0]["rank"]==1
print("EI_8129_RANKING_GATE_PASS = True")