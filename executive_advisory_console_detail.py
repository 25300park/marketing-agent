def build_recommendation_detail_view(*,advisory_id,recommendation,readiness,source_ref):
    return {"advisory_id":str(advisory_id),"recommendation":str(recommendation),"readiness":str(readiness or "UNKNOWN").upper(),"source_ref":str(source_ref),"read_only":True}
