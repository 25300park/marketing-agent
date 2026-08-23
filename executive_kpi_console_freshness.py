def build_kpi_freshness_view(*,freshness,age_seconds):
    return {"freshness":str(freshness or "UNKNOWN").upper(),"age_seconds":age_seconds,"read_only":True}
