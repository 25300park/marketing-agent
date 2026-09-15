from api import app

def ok(value, marker):
    if not value:
        raise AssertionError(marker)
    print(marker, "= PASS")

print("=== PHASE 21 TASK 15 GET-ONLY ADMIN API ===")

client = app.test_client()

routes = [
    "/api/phase21/live-state",
    "/api/phase21/readiness",
    "/api/phase21/authorization",
    "/api/phase21/allowlist",
    "/api/phase21/provider-capability",
    "/api/phase21/kill-switch",
    "/api/phase21/receipts",
    "/api/phase21/audit",
]

for route in routes:
    response = client.get(route)
    ok(response.status_code == 200, f"P21_15_GET_{route.upper().replace('/', '_').replace('-', '_')}")
    payload = response.get_json()
    ok(payload["ok"] is True, f"P21_15_OK_{route.upper().replace('/', '_').replace('-', '_')}")
    ok(payload["mode"] == "READ_ONLY_OPERATIONAL", f"P21_15_READ_ONLY_{route.upper().replace('/', '_').replace('-', '_')}")
    ok(payload["mutation_allowed"] is False, f"P21_15_NO_MUTATION_{route.upper().replace('/', '_').replace('-', '_')}")
    ok(payload["execution_authority"] == "NONE", f"P21_15_NO_EXEC_AUTH_{route.upper().replace('/', '_').replace('-', '_')}")
    ok(payload["external_delivery"] == "NO_EXTERNAL_DELIVERY", f"P21_15_NO_EXTERNAL_{route.upper().replace('/', '_').replace('-', '_')}")

for method in ("post", "put", "patch", "delete"):
    response = getattr(client, method)("/api/phase21/live-state")
    ok(response.status_code in (404, 405), f"P21_15_BLOCK_{method.upper()}")

for forbidden in (
    "/api/phase21/activate",
    "/api/phase21/go-live",
    "/api/phase21/publish",
    "/api/phase21/enable-live",
):
    response = client.post(forbidden)
    ok(response.status_code in (404, 405), f"P21_15_FORBIDDEN_{forbidden.upper().replace('/', '_').replace('-', '_')}")

print("PHASE21_TASK15 = PASS")
