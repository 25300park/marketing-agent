"""VCL-05 Supabase/PostgreSQL read-only preflight.

The connection is forced to SSL and every transaction is read-only.
No credentials are persisted or emitted.
"""

from __future__ import annotations

from pathlib import Path
from urllib.parse import urlsplit
import hashlib
import json
import os

import psycopg


EVIDENCE_VERSION = "VCL05_SUPABASE_PREFLIGHT_V1"


def classify_connection(url: str) -> dict[str, object]:
    parsed = urlsplit(url)
    host = (parsed.hostname or "").lower()
    port = parsed.port or 5432

    if port == 6543:
        mode = "TRANSACTION_POOLER"
    elif host.endswith(".pooler.supabase.com") and port == 5432:
        mode = "SESSION_POOLER"
    elif host.startswith("db.") and host.endswith(".supabase.co") and port == 5432:
        mode = "DIRECT"
    elif host.endswith(".supabase.co") and port == 5432:
        mode = "SUPABASE_5432_OTHER"
    else:
        mode = "OTHER_POSTGRES"

    return {
        "mode": mode,
        "port": port,
        "host_sha256": hashlib.sha256(
            host.encode("utf-8")
        ).hexdigest(),
        "database_name": (
            parsed.path.lstrip("/") or "postgres"
        ),
    }


def run_preflight(url: str) -> dict[str, object]:
    connection_meta = classify_connection(url)

    if connection_meta["mode"] not in {
        "DIRECT",
        "SESSION_POOLER",
        "SUPABASE_5432_OTHER",
    }:
        raise RuntimeError(
            "MIGRATION_CONNECTION_MODE_NOT_ALLOWED"
        )

    with psycopg.connect(
        url,
        connect_timeout=15,
        sslmode="require",
        autocommit=True,
    ) as conn:
        connection_parameters = conn.info.get_parameters()
        client_ssl_mode = str(
            connection_parameters.get("sslmode") or ""
        ).lower()
        client_ssl_required = client_ssl_mode in {
            "require",
            "verify-ca",
            "verify-full",
        }

        with conn.cursor() as cur:
            cur.execute("BEGIN READ ONLY")

            try:
                cur.execute(
                    "SELECT current_setting('transaction_read_only')"
                )
                transaction_read_only = cur.fetchone()[0]

                cur.execute(
                    "SELECT current_setting('server_version')"
                )
                server_version = cur.fetchone()[0]

                cur.execute(
                    "SELECT current_database()"
                )
                current_database = cur.fetchone()[0]

                cur.execute(
                    "SELECT current_schema()"
                )
                current_schema = cur.fetchone()[0]

                cur.execute(
                    "SELECT COALESCE("
                    "(SELECT ssl FROM pg_stat_ssl "
                    "WHERE pid = pg_backend_pid()), "
                    "FALSE)"
                )
                backend_pg_stat_ssl = bool(
                    cur.fetchone()[0]
                )

                cur.execute(
                    "SELECT has_schema_privilege("
                    "current_user, 'public', 'USAGE')"
                )
                public_usage = bool(cur.fetchone()[0])

                cur.execute(
                    "SELECT has_schema_privilege("
                    "current_user, 'public', 'CREATE')"
                )
                public_create = bool(cur.fetchone()[0])

                cur.execute(
                    "SELECT table_name "
                    "FROM information_schema.tables "
                    "WHERE table_schema = 'public' "
                    "AND table_type = 'BASE TABLE' "
                    "ORDER BY table_name"
                )
                public_tables = [
                    row[0]
                    for row in cur.fetchall()
                ]

                cur.execute(
                    "SELECT COUNT(*) "
                    "FROM information_schema.views "
                    "WHERE table_schema = 'public'"
                )
                public_view_count = int(
                    cur.fetchone()[0]
                )

                cur.execute(
                    "SELECT COUNT(*) "
                    "FROM information_schema.table_constraints "
                    "WHERE constraint_schema = 'public'"
                )
                public_constraint_count = int(
                    cur.fetchone()[0]
                )

            finally:
                cur.execute("ROLLBACK")

    evidence = {
        "evidence_version": EVIDENCE_VERSION,
        "connection_mode": connection_meta["mode"],
        "connection_port": connection_meta["port"],
        "target_host_sha256": connection_meta[
            "host_sha256"
        ],
        "database_name": current_database,
        "current_schema": current_schema,
        "server_version": server_version,
        "client_ssl_mode": client_ssl_mode,
        "client_ssl_required": client_ssl_required,
        "backend_pg_stat_ssl": backend_pg_stat_ssl,
        "backend_pg_stat_ssl_interpretation": (
            "INFORMATIONAL_ONLY_FOR_POOLED_CONNECTION"
        ),
        "transaction_read_only": (
            transaction_read_only == "on"
        ),
        "public_schema_usage_privilege": public_usage,
        "public_schema_create_privilege": public_create,
        "public_table_count": len(public_tables),
        "public_tables": public_tables,
        "public_view_count": public_view_count,
        "public_constraint_count": public_constraint_count,
        "target_is_fresh_public_schema": (
            len(public_tables) == 0
            and public_view_count == 0
        ),
        "credentials_included": False,
        "network_used": True,
        "schema_mutated": False,
        "data_mutated": False,
    }

    return evidence


def write_evidence(root: Path, evidence: dict[str, object]) -> None:
    path = (
        root
        / "migration"
        / "vcl05"
        / "supabase_readonly_preflight.json"
    )

    path.write_text(
        json.dumps(
            evidence,
            ensure_ascii=False,
            indent=2,
            sort_keys=True,
        )
        + "\n",
        encoding="utf-8",
        newline="\n",
    )


if __name__ == "__main__":
    db_url = os.environ.get("VCL05_DB_URL", "")

    if not db_url:
        raise SystemExit("VCL05_DB_URL_NOT_SET")

    evidence = run_preflight(db_url)
    write_evidence(Path.cwd(), evidence)

    print(
        "VCL05_R3_CONNECTION_MODE =",
        evidence["connection_mode"],
    )
    print(
        "VCL05_R3_SERVER_VERSION =",
        evidence["server_version"],
    )
    print(
        "VCL05_R3_CLIENT_SSL_MODE =",
        evidence["client_ssl_mode"],
    )
    print(
        "VCL05_R3_CLIENT_SSL_REQUIRED =",
        evidence["client_ssl_required"],
    )
    print(
        "VCL05_R3_BACKEND_PG_STAT_SSL =",
        evidence["backend_pg_stat_ssl"],
    )
    print(
        "VCL05_R3_TRANSACTION_READ_ONLY =",
        evidence["transaction_read_only"],
    )
    print(
        "VCL05_R3_PUBLIC_SCHEMA_USAGE_PRIVILEGE =",
        evidence["public_schema_usage_privilege"],
    )
    print(
        "VCL05_R3_PUBLIC_SCHEMA_CREATE_PRIVILEGE =",
        evidence["public_schema_create_privilege"],
    )
    print(
        "VCL05_R3_PUBLIC_TABLE_COUNT =",
        evidence["public_table_count"],
    )
    print(
        "VCL05_R3_PUBLIC_VIEW_COUNT =",
        evidence["public_view_count"],
    )
    print(
        "VCL05_R3_TARGET_IS_FRESH_PUBLIC_SCHEMA =",
        evidence["target_is_fresh_public_schema"],
    )
    print("VCL05_R3_CREDENTIAL_VALUES_PRINTED = False")
    print("VCL05_R3_READONLY_PREFLIGHT_COMPLETE = True")
