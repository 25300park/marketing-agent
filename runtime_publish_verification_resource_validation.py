from urllib.parse import urlparse
def validate_external_resource(*,external_resource_id,external_url,resource_found):
    p=urlparse(str(external_url or ""))
    valid=bool(external_resource_id) and bool(resource_found) and p.scheme in ("http","https") and bool(p.netloc)
    return {"resource_valid":valid}
