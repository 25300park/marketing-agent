from copy import deepcopy
def normalize_publish_execution_result(response):
    r=deepcopy(response or {})
    return {"normalized":"accepted" in r,"accepted":bool(r.get("accepted")),"provider_request_id":r.get("provider_request_id"),"external_resource_id":r.get("external_resource_id"),"external_url":r.get("external_url"),"http_status":r.get("http_status"),"provider_status":str(r.get("provider_status") or "UNKNOWN").upper()}
