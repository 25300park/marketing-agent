from src.adapters.live_connector_error_classification import classify_connector_error
assert classify_connector_error(error_code="RATE_LIMIT")["error_class"]=="TRANSIENT"
assert classify_connector_error(error_code="AUTH_INVALID")["error_class"]=="SECURITY"
print("PHASE12_TASK_13_ERROR_CLASSIFICATION = PASS")