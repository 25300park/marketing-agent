# -*- coding: utf-8 -*-

from api import app


def require(condition, marker):
    if not condition:
        raise AssertionError(marker)
    print(marker, "= PASS")


print("=== TRACK 4-G STATIC EXPOSURE CONTRACT ===")

client = app.test_client()

targets = [
    "/./.env",
    "/./marketing_agent_memory.db",
    "/./workspace.html",
]

for path in targets:
    response = client.get(path)

    print(
        path,
        "HTTP =",
        response.status_code,
    )

    require(
        response.status_code in {403, 404},
        "PHASE4G_STATIC_BLOCK_"
        + path.replace("/", "_")
              .replace(".", "DOT")
              .upper(),
    )

print("PHASE4G_STATIC_EXPOSURE_CONTRACT = PASS")
