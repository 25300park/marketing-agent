from executive_lessons_learned import build_lesson
r=build_lesson(lesson_id="ls1",lesson_type="FAILURE_PATTERN",summary="x",evidence_refs=["b","a","a"])
assert r["state"]=="DRAFT" and r["evidence_refs"]==["a","b"]
print("EI_879_LESSON_GATE_PASS = True")