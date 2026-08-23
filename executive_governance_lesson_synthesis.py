LESSON_SYNTHESIS_VERSION = "EXECUTIVE_GOVERNANCE_LESSON_SYNTHESIS/v1"

def synthesize_governance_lessons(lessons):
    counts={}
    for item in lessons or []:
        key=(str(item.get("lesson_type") or "UNKNOWN").upper(),str(item.get("summary") or ""))
        counts[key]=counts.get(key,0)+1
    out=[{"lesson_type":k[0],"summary":k[1],"count":c} for k,c in counts.items()]
    out.sort(key=lambda x:(-x["count"],x["lesson_type"],x["summary"]))
    return out
