TREND_VERSION = "EXECUTIVE_DECISION_TRENDS/v1"
def detect_trend(values):
    values=list(values or [])
    if len(values)<2 or any(v is None for v in values): return {"trend":"UNKNOWN","delta":None}
    delta=values[-1]-values[0]
    return {"trend":"UP" if delta>0 else "DOWN" if delta<0 else "FLAT","delta":delta}
