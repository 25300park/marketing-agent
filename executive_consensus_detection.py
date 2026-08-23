CONSENSUS_VERSION = "EXECUTIVE_CONSENSUS_DETECTION/v1"

def detect_consensus(cases):
    counts={}
    for item in cases or []:
        d=str(item.get("direction") or "UNKNOWN").upper()
        if d!="UNKNOWN":
            counts[d]=counts.get(d,0)+1
    if not counts:
        return {"consensus_state":"UNKNOWN","dominant_direction":"UNKNOWN","strength":0.0}
    ordered=sorted(counts.items(), key=lambda x:(-x[1],x[0]))
    direction,count=ordered[0]
    total=sum(counts.values())
    strength=count/total
    state="SUPPORTED" if strength>0.5 else "WEAK" if strength==0.5 else "NONE"
    return {"consensus_state":state,"dominant_direction":direction,"strength":round(strength,6)}
