def bind_expected_outcome(*,summary,outcome_score,confidence):
    return {"summary":str(summary),"outcome_score":float(outcome_score or 0),"confidence":float(confidence or 0),"read_only":True}
