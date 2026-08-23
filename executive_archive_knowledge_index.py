from copy import deepcopy
INDEX_VERSION = "EXECUTIVE_ARCHIVE_KNOWLEDGE_INDEX/v1"

def build_archive_knowledge_index(items):
    rows=[]
    for item in deepcopy(items or []):
        rows.append({
            "knowledge_id":str(item.get("knowledge_id") or ""),
            "lesson_type":str(item.get("lesson_type") or "UNKNOWN").upper(),
            "applicability_scope":str(item.get("applicability_scope") or ""),
            "summary":str(item.get("summary") or ""),
            "evidence_refs":sorted(set(item.get("evidence_refs") or [])),
        })
    rows.sort(key=lambda x:(x["lesson_type"],x["knowledge_id"]))
    return rows
