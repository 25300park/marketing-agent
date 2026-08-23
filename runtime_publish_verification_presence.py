def verify_delivery_presence(*,resource_found,provider_status,external_url):
    healthy=str(provider_status or "").upper() not in ("DELETED","MISSING","FAILED","ERROR","UNKNOWN","")
    present=bool(resource_found) and healthy and bool(external_url)
    return {"delivery_present":present,"provider_healthy":healthy}
