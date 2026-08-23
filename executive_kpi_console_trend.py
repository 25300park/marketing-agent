def build_kpi_trend_view(*,current_value,previous_value,trend_state):
    delta=None
    if current_value is not None and previous_value is not None:
        delta=round(float(current_value)-float(previous_value),10)
    return {"current_value":current_value,"previous_value":previous_value,"delta":delta,"trend_state":str(trend_state or "UNKNOWN").upper(),"recalculated":False}
