SUCCESS_VERSION = "EXECUTIVE_SUCCESS_PATTERN_SYNTHESIS/v1"

def synthesize_success_patterns(cases):
    counts={}
    for item in cases or []:
        if str(item.get("effectiveness") or "").upper()!="EFFECTIVE":
            continue
        p=str(item.get("pattern") or "")
        if p:
            counts[p]=counts.get(p,0)+1
    out=[{"pattern":p,"count":c} for p,c in counts.items()]
    out.sort(key=lambda x:(-x["count"],x["pattern"]))
    return out
