def build_lead_quality_summary(*,score,trend,confidence,freshness):
    return {
        "score":float(score or 0),
        "trend":str(trend).upper(),
        "confidence":float(confidence or 0),
        "freshness":str(freshness).upper(),
        "read_only":True,
    }
