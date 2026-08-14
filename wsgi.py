"""
Phase 1-P-8
Production WSGI Entry Point
"""

from api import app

from connectors.runtime_lifecycle import (
    startup_runtime,
)


startup_result = (
    startup_runtime()
)

if not startup_result.get(
    "ok"
):
    raise RuntimeError(
        "PRODUCTION_RUNTIME_STARTUP_FAILED:"
        + str(
            startup_result
        )
    )


application = app
