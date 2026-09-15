def normalize_connector_response(*,connector,response):
    r=dict(response or {})
    ext=r.get("id") or r.get("external_resource_id")
    ok=bool(r.get("ok")) and bool(ext)
    return {"connector":str(connector).upper(),"normalization_state":"READY" if ok else "BLOCKED","accepted":bool(r.get("ok")),"external_resource_id":ext,"external_url":r.get("url"),"provider_status":str(r.get("status") or "UNKNOWN").upper()}
