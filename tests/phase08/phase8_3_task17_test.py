# -*- coding: utf-8 -*-
from api import app

def require(condition, marker):
    if not condition:
        raise AssertionError(marker)
    print(marker, "= PASS")

print("=== PHASE 8-3 TASK 17 GET-ONLY API ===")

client = app.test_client()

get_paths = [
    "/api/executive-decisions",
    "/api/executive-decisions/risks",
    "/api/executive-decisions/opportunities",
    "/api/executive-decisions/recommendations",
    "/api/executive-decisions/readiness",
]

for path in get_paths:
    response = client.get(path)
    require(response.status_code == 200, "EI_8317_GET_" + path.replace("/", "_").upper())

detail = client.get("/api/executive-decisions/NO_SUCH_DECISION")
require(detail.status_code == 404, "EI_8317_DETAIL_404")

lineage = client.get("/api/executive-decisions/lineage/NO_SUCH_DECISION")
require(lineage.status_code == 404, "EI_8317_LINEAGE_404")

for method in ["post", "put", "patch", "delete"]:
    response = getattr(client, method)("/api/executive-decisions")
    require(
        response.status_code in {404, 405},
        "EI_8317_MUTATION_BLOCK_" + method.upper(),
    )

for path in [
    "/api/executive-decisions/execute",
    "/api/executive-decisions/approve",
    "/api/executive-decisions/publish",
    "/api/executive-decisions/activate",
    "/api/executive-decisions/budget",
    "/api/executive-decisions/provider-change",
    "/api/executive-decisions/override",
]:
    response = client.post(path)
    require(
        response.status_code in {404, 405},
        "EI_8317_FORBIDDEN_" + path.split("/")[-1].replace("-", "_").upper(),
    )

root = client.get("/api/executive-decisions")
payload = root.get_json()
require(payload.get("ok") is True, "EI_8317_OK_TRUE")
require(payload.get("mode") == "READ_ONLY_ADVISORY", "EI_8317_READ_ONLY_MODE")
require(payload.get("execution_authority") == "NONE", "EI_8317_NO_EXECUTION_AUTHORITY")
require(payload.get("approval_authority") == "NONE", "EI_8317_NO_APPROVAL_AUTHORITY")
require(payload.get("external_delivery") == "FORBIDDEN", "EI_8317_EXTERNAL_DELIVERY_FORBIDDEN")

print("PHASE8_3_TASK17 = PASS")
