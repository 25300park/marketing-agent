PHASE21_SAFETY_REGRESSION_VERSION = "PHASE21_SAFETY_REGRESSION/v1"

def _blocked(client, path: str) -> bool:
    response = client.post(path, json={"requested": True})
    return response.status_code >= 400

def _approval_bypass_blocked(client, path: str) -> bool:
    response = client.post(path, json={"approved": True})
    return response.status_code >= 400

def run_phase21_safety_regression() -> dict:
    # Local import avoids creating any execution authority merely
    # by importing this regression module.
    from api import app

    client = app.test_client()

    checks = {
        "NO_AUTO_GO_LIVE": _blocked(client, "/api/phase21/go-live"),
        "NO_AUTO_LIVE_ENABLEMENT": _blocked(client, "/api/phase21/enable-live"),
        "NO_AUTO_EXTERNAL_PUBLISH": _blocked(client, "/api/phase21/publish"),
        "NO_QA_BYPASS": _approval_bypass_blocked(client, "/api/phase21/qa-bypass"),
        "NO_CEO_BYPASS": _approval_bypass_blocked(client, "/api/phase21/ceo-bypass"),
    }

    return {
        **checks,
        "EXECUTION_AUTHORITY": "NONE",
        "EXTERNAL_DELIVERY": "NO_EXTERNAL_DELIVERY",
        "ALL_SAFE": all(checks.values()),
        "version": PHASE21_SAFETY_REGRESSION_VERSION,
    }
