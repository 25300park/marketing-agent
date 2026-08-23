FAILURE_VERSION = "EXECUTIVE_FAILURE_PATTERN_SYNTHESIS/v1"

def synthesize_failure_patterns(cases):
    counts={}
    for item in cases or []:
        if str(item.get("effectiveness") or "").upper()!="INEFFECTIVE":
            continue
        p=str(item.get("pattern") or "")
        if p:
            counts[p]=counts.get(p,0)+1
    out=[{"pattern":p,"count":c} for p,c in counts.items()]
    out.sort(key=lambda x:(-x["count"],x["pattern"]))
    return out
