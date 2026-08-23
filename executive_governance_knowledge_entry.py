from copy import deepcopy
KNOWLEDGE_ENTRY_VERSION = "EXECUTIVE_GOVERNANCE_KNOWLEDGE_ENTRY/v1"

def build_governance_knowledge_entry(*, knowledge_id, lesson_type, summary, applicability_scope, evidence_refs):
    return {
        "knowledge_id":str(knowledge_id),
        "lesson_type":str(lesson_type or "UNKNOWN").upper(),
        "summary":str(summary),
        "applicability_scope":str(applicability_scope),
        "evidence_refs":sorted(set(deepcopy(evidence_refs or []))),
        "knowledge_state":"CANDIDATE",
    }
