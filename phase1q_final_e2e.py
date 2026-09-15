import json
import os
import subprocess
import urllib.request
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(".env")


RESULTS = {}


def record(name, passed):
    passed = bool(passed)
    RESULTS[name] = passed
    print(
        f"{name} =",
        passed
    )


# =====================================================
# 1. Configuration
# =====================================================

from src.foundations.app_config import (
    get_app_config,
    validate_app_config,
)

config = get_app_config()
config_report = validate_app_config()

record(
    "DEPLOYMENT_CONFIGURATION_PASS",
    config_report.get("ok") is True
)


# =====================================================
# 2. Secret Governance
# =====================================================

from secret_governance import (
    get_secret_governance_report,
)

secret_report = (
    get_secret_governance_report()
)

record(
    "DEPLOYMENT_SECRET_GOVERNANCE_PASS",
    secret_report.get("ok") is True
)


# =====================================================
# 3. Database Integrity
# =====================================================

from database_safety import (
    sqlite_integrity_check,
    list_database_backups,
)

from memory_store import (
    DB_PATH,
)

db_integrity = (
    sqlite_integrity_check(
        DB_PATH
    )
)

record(
    "DEPLOYMENT_DATABASE_INTEGRITY_PASS",
    db_integrity.get("ok") is True
)


# =====================================================
# 4. Backup Availability
# =====================================================

backups = (
    list_database_backups()
)

record(
    "DEPLOYMENT_BACKUP_AVAILABLE_PASS",
    len(backups) >= 1
)


# =====================================================
# 5. Production Process Topology
# =====================================================

try:
    output = subprocess.check_output(
        [
            "wmic",
            "process",
            "where",
            "name='python.exe'",
            "get",
            "ProcessId,CommandLine",
        ],
        text=True,
        errors="ignore",
    )

    supervisor_count = (
        output.count(
            "production_supervisor.py"
        )
    )

    server_count = (
        output.count(
            "production_server.py"
        )
    )

    api_lines = [
        line
        for line in output.splitlines()
        if "api.py" in line
        and "mock_rest_api.py"
        not in line
    ]

    topology_ok = (
        supervisor_count == 1
        and
        server_count == 1
        and
        len(api_lines) == 0
    )

except Exception:
    topology_ok = False


record(
    "DEPLOYMENT_PROCESS_TOPOLOGY_PASS",
    topology_ok
)


# =====================================================
# 6. Liveness
# =====================================================

with urllib.request.urlopen(
    "http://127.0.0.1:5000/health/live",
    timeout=5,
) as response:

    live = json.load(response)

    live_headers = response.headers

    live_ok = (
        response.status == 200
        and
        live.get("ok") is True
        and
        live.get("status") == "ALIVE"
    )


record(
    "DEPLOYMENT_LIVENESS_PASS",
    live_ok
)


# =====================================================
# 7. Readiness
# =====================================================

with urllib.request.urlopen(
    "http://127.0.0.1:5000/health/ready",
    timeout=10,
) as response:

    ready = json.load(response)

    readiness_ok = (
        response.status == 200
        and
        ready.get("ok") is True
        and
        ready.get("status") == "READY"
    )


record(
    "DEPLOYMENT_READINESS_PASS",
    readiness_ok
)


# =====================================================
# 8. Waitress
# =====================================================

server_header = str(
    live_headers.get(
        "Server",
        ""
    )
).lower()

record(
    "DEPLOYMENT_WAITRESS_PASS",
    (
        "waitress"
        in server_header
        and
        "werkzeug"
        not in server_header
    )
)


# =====================================================
# 9. Security Headers
# =====================================================

security_ok = (
    live_headers.get(
        "X-Content-Type-Options"
    ) == "nosniff"
    and
    live_headers.get(
        "X-Frame-Options"
    ) == "DENY"
    and
    live_headers.get(
        "Referrer-Policy"
    ) == "no-referrer"
    and
    live_headers.get(
        "Cache-Control"
    ) == "no-store"
)

record(
    "DEPLOYMENT_SECURITY_HEADERS_PASS",
    security_ok
)


# =====================================================
# 10. Dashboard
# =====================================================

with urllib.request.urlopen(
    "http://127.0.0.1:5000/api/dashboard",
    timeout=10,
) as response:

    dashboard_payload = (
        json.load(response)
    )


dashboard = (
    dashboard_payload.get(
        "dashboard",
        {}
    )
)

dashboard_ok = (
    dashboard_payload.get("ok") is True
    and
    isinstance(
        dashboard.get(
            "production_runtime"
        ),
        dict
    )
    and
    isinstance(
        dashboard.get(
            "multi_source_scheduler"
        ),
        dict
    )
    and
    isinstance(
        dashboard.get(
            "source_runtime_guards"
        ),
        dict
    )
    and
    isinstance(
        dashboard.get(
            "orchestrator_history"
        ),
        dict
    )
    and
    isinstance(
        dashboard.get(
            "production_alerts"
        ),
        dict
    )
)

record(
    "DEPLOYMENT_DASHBOARD_PASS",
    dashboard_ok
)


# =====================================================
# 11. Runtime Consistency
# =====================================================

from gemini_bridge import (
    validate_persistent_runtime_consistency,
    get_operational_mode,
)

runtime_consistency = (
    validate_persistent_runtime_consistency()
)

runtime_ok = (
    runtime_consistency.get("ok") is True
    and
    get_operational_mode()
    != "SAFE_READ_ONLY"
)

record(
    "DEPLOYMENT_RUNTIME_CONSISTENCY_PASS",
    runtime_ok
)


# =====================================================
# 12. Logging
# =====================================================

production_log = Path(
    "logs/production.log"
)

supervisor_log = Path(
    "logs/supervisor.log"
)

record(
    "DEPLOYMENT_LOGGING_PASS",
    (
        production_log.exists()
        and
        supervisor_log.exists()
    )
)


# =====================================================
# 13. Operations Documentation
# =====================================================

runbook = Path(
    "docs/operations/"
    "PHASE1Q_PRODUCTION_DEPLOYMENT_RUNBOOK.md"
)

rollback = Path(
    "docs/operations/"
    "ROLLBACK_QUICK_GUIDE.md"
)

record(
    "DEPLOYMENT_RUNBOOK_PASS",
    (
        runbook.exists()
        and
        rollback.exists()
    )
)


# =====================================================
# 14. Git Secret Exclusion
# =====================================================

try:
    tracked = subprocess.check_output(
        [
            "git",
            "ls-files",
        ],
        text=True,
    ).splitlines()

    dangerous = []

    for item in tracked:

        normalized = (
            item.replace(
                "\\",
                "/"
            )
        )

        if (
            normalized == ".env"
            or
            normalized.startswith(
                "credentials/"
            )
            or
            normalized.startswith(
                "backups/"
            )
            or
            normalized.endswith(
                ".pem"
            )
            or
            normalized.endswith(
                ".key"
            )
        ):
            dangerous.append(
                normalized
            )

    git_safe = (
        len(dangerous)
        == 0
    )

except Exception:
    git_safe = False


record(
    "DEPLOYMENT_GIT_SECRET_EXCLUSION_PASS",
    git_safe
)


# =====================================================
# Final
# =====================================================

final_pass = all(
    RESULTS.values()
)

print()
print(
    "PHASE1Q_FINAL_PRODUCTION_DEPLOYMENT_E2E_PASS =",
    final_pass
)

if not final_pass:

    print()

    print(
        "FAILED_CHECKS =",
        [
            name
            for name, passed
            in RESULTS.items()
            if not passed
        ]
    )

    raise SystemExit(1)
