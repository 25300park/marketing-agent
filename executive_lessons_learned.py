from copy import deepcopy
LESSON_VERSION = "EXECUTIVE_LESSONS_LEARNED/v1"

def build_lesson(*, lesson_id, lesson_type, summary, evidence_refs):
    return {
        "lesson_id":str(lesson_id),
        "lesson_type":str(lesson_type or "UNKNOWN").upper(),
        "summary":str(summary),
        "evidence_refs":sorted(set(deepcopy(evidence_refs or []))),
        "state":"DRAFT",
    }
