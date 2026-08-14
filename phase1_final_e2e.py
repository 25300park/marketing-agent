import subprocess
import sys
import json
import urllib.request

RESULTS = {}


def record(name, passed):
    passed = bool(passed)
    RESULTS[name] = passed
    print(f"{name} =", passed)


def run_script(script, expected_marker):
    result = subprocess.run(
        [
            sys.executable,
            script,
        ],
        capture_output=True,
        text=True,
    )

    print()
    print(
        "=================================================="
    )
    print(
        "RUNNING:",
        script
    )
    print(
        "=================================================="
    )

    print(result.stdout)

    if result.stderr:
        print(result.stderr)

    return (
        result.returncode == 0
        and
        expected_marker in result.stdout
    )


# ==================================================
# 1. Phase 1-P
# ==================================================

record(
    "PHASE1_FINAL_P_PASS",
    run_script(
        "phase1p_final_e2e.py",
        "PHASE1P_FINAL",
    ),
)


# ==================================================
# 2. Phase 1-Q
# ==================================================

record(
    "PHASE1_FINAL_Q_PASS",
    run_script(
        "phase1q_final_e2e.py",
        "PHASE1Q_FINAL_PRODUCTION_DEPLOYMENT_E2E_PASS = True",
    ),
)


# ==================================================
# 3. Phase 1-R
# ==================================================

record(
    "PHASE1_FINAL_R_PASS",
    run_script(
        "phase1r_final_e2e.py",
        "PHASE1R_FINAL_REAL_PRODUCTION_CONNECTOR_PASS = True",
    ),
)


# ==================================================
# 4. Liveness
# ==================================================

try:
    with urllib.request.urlopen(
        "http://127.0.0.1:5000/health/live",
        timeout=10,
    ) as response:
        live = json.load(response)

    live_pass = (
        live.get("ok") is True
        and
        live.get("status") == "ALIVE"
    )

except Exception as exc:
    print(
        "LIVENESS_ERROR =",
        repr(exc)
    )
    live_pass = False

record(
    "PHASE1_FINAL_LIVENESS_PASS",
    live_pass,
)


# ==================================================
# 5. Readiness
# ==================================================

try:
    with urllib.request.urlopen(
        "http://127.0.0.1:5000/health/ready",
        timeout=10,
    ) as response:
        ready = json.load(response)

    ready_pass = (
        ready.get("ok") is True
        and
        ready.get("status") == "READY"
    )

except Exception as exc:
    print(
        "READINESS_ERROR =",
        repr(exc)
    )
    ready_pass = False

record(
    "PHASE1_FINAL_READINESS_PASS",
    ready_pass,
)


# ==================================================
# 6. Dashboard
# ==================================================

try:
    with urllib.request.urlopen(
        "http://127.0.0.1:5000/api/dashboard",
        timeout=10,
    ) as response:
        payload = json.load(response)

    dashboard = payload.get(
        "dashboard",
        {},
    )

    monitor = dashboard.get(
        "production_connector_monitoring",
        {},
    )

    dashboard_pass = (
        payload.get("ok") is True
        and
        monitor.get("status") == "NORMAL"
        and
        monitor.get(
            "unrecovered_failures"
        ) == 0
    )

except Exception as exc:
    print(
        "DASHBOARD_ERROR =",
        repr(exc)
    )
    dashboard_pass = False

record(
    "PHASE1_FINAL_DASHBOARD_PASS",
    dashboard_pass,
)


# ==================================================
# Final
# ==================================================

print()
print(
    "=================================================="
)
print(
    "PHASE 1 FINAL RESULT"
)
print(
    "=================================================="
)

final_pass = all(
    RESULTS.values()
)

for key, value in RESULTS.items():
    print(
        key,
        "=",
        value
    )

print()

print(
    "PHASE1_FULL_SYSTEM_FINAL_PASS =",
    final_pass
)

if not final_pass:
    print(
        "FAILED_CHECKS =",
        [
            key
            for key, value
            in RESULTS.items()
            if not value
        ]
    )

    raise SystemExit(1)
