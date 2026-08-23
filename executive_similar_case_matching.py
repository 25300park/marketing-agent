MATCHING_VERSION = "EXECUTIVE_SIMILAR_CASE_MATCHING/v1"

def score_similar_case(*, query_terms, case_terms):
    q={str(x).lower() for x in (query_terms or []) if str(x).strip()}
    c={str(x).lower() for x in (case_terms or []) if str(x).strip()}
    if not q or not c:
        return {"match_state":"UNKNOWN","score":0.0}
    score=len(q & c)/len(q | c)
    state="MATCHED" if score>=.6 else "PARTIAL" if score>0 else "NO_MATCH"
    return {"match_state":state,"score":round(score,6)}
