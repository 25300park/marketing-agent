from copy import deepcopy
REQUEST_VERSION = "EXECUTIVE_ADVISORY_REQUEST/v1"

def normalize_advisory_request(payload):
    data=deepcopy(payload or {})
    rid=str(data.get("request_id") or "").strip()
    question=str(data.get("question") or "").strip().lower()
    scope=str(data.get("scope") or "").strip().lower()
    if not rid or not question:
        raise ValueError("ADVISORY_REQUEST_REQUIRED")
    return {"request_id":rid,"question":question,"scope":scope}
