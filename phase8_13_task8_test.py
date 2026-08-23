from executive_governance_lesson_synthesis import synthesize_governance_lessons
r=synthesize_governance_lessons([{"lesson_type":"EVIDENCE_GAP","summary":"need stronger evidence"},{"lesson_type":"EVIDENCE_GAP","summary":"need stronger evidence"}])
assert r[0]["lesson_type"]=="EVIDENCE_GAP" and r[0]["count"]==2
print("EI_8138_LESSON_SYNTHESIS_GATE_PASS = True")