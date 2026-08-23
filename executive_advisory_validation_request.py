from copy import deepcopy
REQUEST_VERSION = "EXECUTIVE_ADVISORY_VALIDATION_REQUEST/v1"

def normalize_validation_request(payload):
    data = deepcopy(payload or {})
    validation_id = str(data.get("validation_id") or "").strip()
    advisory_id = str(data.get("advisory_id") or "").strip()
    question = str(data.get("decision_question") or "").strip().lower()
    scope = str(data.get("scope") or "").strip().lower()
    if not validation_id or not advisory_id or not question:
        raise ValueError("VALIDATION_REQUEST_REQUIRED")
    return {
        "validation_id": validation_id,
        "advisory_id": advisory_id,
        "decision_question": question,
        "scope": scope,
    }
