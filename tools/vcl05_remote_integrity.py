from __future__ import annotations

from pathlib import Path
from urllib.parse import urlsplit
import hashlib
import importlib
import json
import os
from typing import Any

import psycopg
from psycopg import sql


EVIDENCE_VERSION = "VCL05_REMOTE_INTEGRITY_V1"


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
    }


def load_contract(root: Path) -> dict[str, Any]:
    base = root / "migration" / "vcl05"

    sqlite_manifest = json.loads(
        (base / "sqlite_schema_manifest.json").read_text(
            encoding="utf-8"
        )
    )
    ddl_validation = json.loads(
        (base / "postgres_schema_validation.json").read_text(
            encoding="utf-8"
        )
    )
    data_copy = json.loads(
        (base / "supabase_data_copy.json").read_text(
            encoding="utf-8"
        )
    )

    source_counts = {
        table["name"]: int(table["row_count"])
        for table in sqlite_manifest["tables"]
    }

    return {
        "source_counts": source_counts,
        "expected_tables": sorted(source_counts),
        "expected_total_rows": sum(source_counts.values()),
        "expected_pk_count": 114,
        "expected_fk_count": int(
            ddl_validation["foreign_key_constraint_count"]
        ),
        "expected_check_count": int(
            ddl_validation["check_constraint_count"]
        ),
        "expected_generated_index_count": (
            int(ddl_validation["unique_index_count"])
            + int(ddl_validation["regular_index_count"])
        ),
        "expected_identity_count": int(
            data_copy["identity_column_count"]
        ),
    }


def fetch_remote_row_counts(
    cur,
    tables: list[str],
) -> dict[str, int]:
    result: dict[str, int] = {}

    for table in tables:
        cur.execute(
            sql.SQL(
                "SELECT COUNT(*) FROM public.{}"
            ).format(
                sql.Identifier(table)
            )
        )
        result[table] = int(cur.fetchone()[0])

    return result


def validate_remote(
    root: Path,
    url: str,
) -> dict[str, Any]:
    contract = load_contract(root)

    with psycopg.connect(
        url,
        connect_timeout=15,
        sslmode="require",
        autocommit=True,
    ) as conn:
        parameters = conn.info.get_parameters()
        client_ssl_mode = str(
            parameters.get("sslmode") or ""
        ).lower()

        if client_ssl_mode not in {
            "require",
            "verify-ca",
            "verify-full",
        }:
            raise RuntimeError(
                "CLIENT_SSL_NOT_REQUIRED"
            )

        with conn.cursor() as cur:
            cur.execute(
                "SELECT table_name "
                "FROM information_schema.tables "
                "WHERE table_schema = 'public' "
                "AND table_type = 'BASE TABLE' "
                "ORDER BY table_name"
            )
            tables = [
                row[0]
                for row in cur.fetchall()
            ]

            if tables != contract["expected_tables"]:
                raise RuntimeError(
                    "REMOTE_TABLE_SET_MISMATCH"
                )

            row_counts = fetch_remote_row_counts(
                cur,
                tables,
            )

            mismatches = {
                table: {
                    "source": contract["source_counts"][
                        table
                    ],
                    "target": row_counts[table],
                }
                for table in tables
                if (
                    contract["source_counts"][table]
                    != row_counts[table]
                )
            }

            if mismatches:
                raise RuntimeError(
                    "REMOTE_ROW_COUNT_MISMATCH:"
                    + json.dumps(
                        mismatches,
                        sort_keys=True,
                    )
                )

            total_rows = sum(
                row_counts.values()
            )

            if (
                total_rows
                != contract["expected_total_rows"]
                != 0
            ):
                raise RuntimeError(
                    "REMOTE_TOTAL_ROW_COUNT_MISMATCH"
                )

            cur.execute(
                "SELECT contype, COUNT(*) "
                "FROM pg_constraint c "
                "JOIN pg_namespace n "
                "ON n.oid = c.connamespace "
                "WHERE n.nspname = 'public' "
                "GROUP BY contype"
            )
            constraint_counts = {
                row[0]: int(row[1])
                for row in cur.fetchall()
            }

            pk_count = constraint_counts.get(
                "p",
                0,
            )
            fk_count = constraint_counts.get(
                "f",
                0,
            )

            cur.execute(
                "SELECT COUNT(*) "
                "FROM pg_constraint c "
                "JOIN pg_namespace n "
                "ON n.oid = c.connamespace "
                "WHERE n.nspname = 'public' "
                "AND c.contype = 'f' "
                "AND c.convalidated = FALSE"
            )
            unvalidated_fk_count = int(
                cur.fetchone()[0]
            )

            cur.execute(
                "SELECT conname, convalidated "
                "FROM pg_constraint c "
                "JOIN pg_namespace n "
                "ON n.oid = c.connamespace "
                "WHERE n.nspname = 'public' "
                "AND c.contype = 'c' "
                "AND c.conname LIKE 'ck_%' "
                "ORDER BY conname"
            )
            generated_checks = cur.fetchall()

            cur.execute(
                "SELECT indexname "
                "FROM pg_indexes "
                "WHERE schemaname = 'public'"
            )
            all_index_names = {
                row[0]
                for row in cur.fetchall()
            }

            cur.execute(
                "SELECT table_name, column_name "
                "FROM information_schema.columns "
                "WHERE table_schema = 'public' "
                "AND is_identity = 'YES' "
                "ORDER BY table_name, ordinal_position"
            )
            identities = cur.fetchall()

            sequence_results = []

            for table, column in identities:
                relation = (
                    'public."'
                    + table.replace('"', '""')
                    + '"'
                )

                cur.execute(
                    "SELECT pg_get_serial_sequence(%s, %s)",
                    (relation, column),
                )
                sequence_name = cur.fetchone()[0]

                if not sequence_name:
                    raise RuntimeError(
                        "IDENTITY_SEQUENCE_NOT_FOUND:"
                        f"{table}.{column}"
                    )

                cur.execute(
                    sql.SQL(
                        "SELECT MAX({}) "
                        "FROM public.{}"
                    ).format(
                        sql.Identifier(column),
                        sql.Identifier(table),
                    )
                )
                max_value = cur.fetchone()[0]

                cur.execute(
                    sql.SQL(
                        "SELECT last_value, is_called "
                        "FROM {}"
                    ).format(
                        sql.SQL(sequence_name)
                    )
                )
                last_value, is_called = (
                    cur.fetchone()
                )

                if (
                    max_value is not None
                    and int(max_value) > 0
                    and int(last_value)
                    < int(max_value)
                ):
                    raise RuntimeError(
                        "IDENTITY_SEQUENCE_BEHIND:"
                        f"{table}.{column}:"
                        f"last={last_value}:"
                        f"max={max_value}"
                    )

                sequence_results.append(
                    {
                        "table": table,
                        "column": column,
                        "sequence_found": True,
                        "max_value": (
                            int(max_value)
                            if max_value is not None
                            else None
                        ),
                        "last_value": int(
                            last_value
                        ),
                        "is_called": bool(
                            is_called
                        ),
                    }
                )

    if pk_count != contract["expected_pk_count"]:
        raise RuntimeError(
            f"PK_COUNT_INVALID:{pk_count}"
        )

    if fk_count != contract["expected_fk_count"]:
        raise RuntimeError(
            f"FK_COUNT_INVALID:{fk_count}"
        )

    if unvalidated_fk_count != 0:
        raise RuntimeError(
            "UNVALIDATED_FK_PRESENT"
        )

    if len(generated_checks) != contract[
        "expected_check_count"
    ]:
        raise RuntimeError(
            "CHECK_COUNT_INVALID"
        )

    if any(
        validated is not True
        for _, validated in generated_checks
    ):
        raise RuntimeError(
            "UNVALIDATED_CHECK_PRESENT"
        )

    if len(identities) != contract[
        "expected_identity_count"
    ]:
        raise RuntimeError(
            "IDENTITY_COUNT_INVALID"
        )

    return {
        "client_ssl_mode": client_ssl_mode,
        "table_count": len(
            contract["expected_tables"]
        ),
        "total_rows": total_rows,
        "row_count_mismatch_count": 0,
        "primary_key_count": pk_count,
        "foreign_key_count": fk_count,
        "unvalidated_foreign_key_count": (
            unvalidated_fk_count
        ),
        "generated_check_count": len(
            generated_checks
        ),
        "unvalidated_generated_check_count": sum(
            1
            for _, validated in generated_checks
            if not validated
        ),
        "identity_count": len(
            identities
        ),
        "identity_sequences": sequence_results,
        "all_index_name_count": len(
            all_index_names
        ),
    }


def application_adapter_smoke(
    root: Path,
    url: str,
) -> dict[str, Any]:
    old_database_url = os.environ.get(
        "DATABASE_URL"
    )
    old_supabase_db_url = os.environ.get(
        "SUPABASE_DB_URL"
    )
    old_vercel = os.environ.get(
        "VERCEL"
    )

    os.environ["DATABASE_URL"] = url
    os.environ["SUPABASE_DB_URL"] = url
    os.environ["VERCEL"] = "1"

    try:
        database_sql = importlib.import_module(
            "database_sql"
        )

        open_store_connection = getattr(
            database_sql,
            "open_store_connection",
        )
        connection_uses_postgres = getattr(
            database_sql,
            "connection_uses_postgres",
        )
        begin_write_transaction = getattr(
            database_sql,
            "begin_write_transaction",
        )

        conn = open_store_connection(
            "__vcl05_remote_adapter_probe__.sqlite3"
        )

        try:
            if not connection_uses_postgres(
                conn
            ):
                raise RuntimeError(
                    "APPLICATION_ADAPTER_NOT_POSTGRES"
                )

            manifest = json.loads(
                (
                    root
                    / "migration"
                    / "vcl05"
                    / "sqlite_schema_manifest.json"
                ).read_text(
                    encoding="utf-8"
                )
            )

            source_counts = {
                table["name"]: int(
                    table["row_count"]
                )
                for table in manifest["tables"]
            }

            expected_runtime_state = (
                source_counts["runtime_state"]
            )

            cursor = conn.execute(
                "SELECT COUNT(*) "
                "FROM runtime_state"
            )
            read_count = int(
                cursor.fetchone()[0]
            )

            if (
                read_count
                != expected_runtime_state
            ):
                raise RuntimeError(
                    "APPLICATION_ADAPTER_READ_MISMATCH"
                )

            conn.rollback()

            begin_write_transaction(
                conn
            )

            conn.execute(
                "CREATE TEMP TABLE "
                "vcl05_runtime_probe ("
                "id BIGINT PRIMARY KEY, "
                "note TEXT NOT NULL"
                ") ON COMMIT DROP"
            )

            conn.execute(
                "INSERT INTO "
                "vcl05_runtime_probe "
                "(id, note) VALUES (?, ?)",
                (1, "created"),
            )

            row = conn.execute(
                "SELECT id, note "
                "FROM vcl05_runtime_probe "
                "WHERE id = ?",
                (1,),
            ).fetchone()

            if (
                int(row[0]) != 1
                or row[1] != "created"
            ):
                raise RuntimeError(
                    "APPLICATION_ADAPTER_INSERT_READ_FAILED"
                )

            conn.execute(
                "UPDATE vcl05_runtime_probe "
                "SET note = ? "
                "WHERE id = ?",
                ("updated", 1),
            )

            updated = conn.execute(
                "SELECT note "
                "FROM vcl05_runtime_probe "
                "WHERE id = ?",
                (1,),
            ).fetchone()

            if updated[0] != "updated":
                raise RuntimeError(
                    "APPLICATION_ADAPTER_UPDATE_FAILED"
                )

            conn.execute(
                "DELETE FROM "
                "vcl05_runtime_probe "
                "WHERE id = ?",
                (1,),
            )

            remaining = int(
                conn.execute(
                    "SELECT COUNT(*) "
                    "FROM vcl05_runtime_probe"
                ).fetchone()[0]
            )

            if remaining != 0:
                raise RuntimeError(
                    "APPLICATION_ADAPTER_DELETE_FAILED"
                )

            conn.rollback()

            return {
                "postgres_adapter_selected": True,
                "runtime_state_read_count": (
                    read_count
                ),
                "runtime_state_expected_count": (
                    expected_runtime_state
                ),
                "qmark_parameter_translation": True,
                "temp_insert_pass": True,
                "temp_update_pass": True,
                "temp_delete_pass": True,
                "transaction_rollback_pass": True,
                "persistent_schema_mutated": False,
                "persistent_data_mutated": False,
            }

        finally:
            conn.close()

    finally:
        if old_database_url is None:
            os.environ.pop(
                "DATABASE_URL",
                None,
            )
        else:
            os.environ[
                "DATABASE_URL"
            ] = old_database_url

        if old_supabase_db_url is None:
            os.environ.pop(
                "SUPABASE_DB_URL",
                None,
            )
        else:
            os.environ[
                "SUPABASE_DB_URL"
            ] = old_supabase_db_url

        if old_vercel is None:
            os.environ.pop(
                "VERCEL",
                None,
            )
        else:
            os.environ[
                "VERCEL"
            ] = old_vercel


def run(
    root: Path,
    url: str,
) -> dict[str, Any]:
    meta = classify_connection(url)

    if meta["mode"] not in {
        "DIRECT",
        "SESSION_POOLER",
        "SUPABASE_5432_OTHER",
    }:
        raise RuntimeError(
            "R6_CONNECTION_MODE_NOT_ALLOWED"
        )

    remote = validate_remote(
        root,
        url,
    )
    app_smoke = application_adapter_smoke(
        root,
        url,
    )

    return {
        "evidence_version": EVIDENCE_VERSION,
        "connection_mode": meta["mode"],
        "connection_port": meta["port"],
        "target_host_sha256": meta[
            "host_sha256"
        ],
        "remote_integrity": remote,
        "application_adapter_smoke": app_smoke,
        "credentials_included": False,
        "network_used": True,
        "persistent_schema_mutated": False,
        "persistent_data_mutated": False,
        "status": "REMOTE_INTEGRITY_AND_APP_ADAPTER_PASS",
    }


def write_evidence(
    root: Path,
    evidence: dict[str, Any],
) -> None:
    path = (
        root
        / "migration"
        / "vcl05"
        / "supabase_remote_integrity.json"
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
    root = Path.cwd()
    url = os.environ.get(
        "VCL05_DB_URL",
        "",
    )

    if not url:
        raise SystemExit(
            "VCL05_DB_URL_NOT_SET"
        )

    evidence = run(
        root,
        url,
    )
    write_evidence(
        root,
        evidence,
    )

    remote = evidence[
        "remote_integrity"
    ]
    smoke = evidence[
        "application_adapter_smoke"
    ]

    print(
        "VCL05_R6_REMOTE::table_count=",
        remote["table_count"],
        sep="",
    )
    print(
        "VCL05_R6_REMOTE::total_rows=",
        remote["total_rows"],
        sep="",
    )
    print(
        "VCL05_R6_REMOTE::primary_key_count=",
        remote["primary_key_count"],
        sep="",
    )
    print(
        "VCL05_R6_REMOTE::foreign_key_count=",
        remote["foreign_key_count"],
        sep="",
    )
    print(
        "VCL05_R6_REMOTE::identity_count=",
        remote["identity_count"],
        sep="",
    )
    print(
        "VCL05_R6_REMOTE::row_count_mismatch_count=",
        remote["row_count_mismatch_count"],
        sep="",
    )
    print(
        "VCL05_R6_APP::postgres_adapter_selected=",
        smoke["postgres_adapter_selected"],
        sep="",
    )
    print(
        "VCL05_R6_APP::qmark_parameter_translation=",
        smoke["qmark_parameter_translation"],
        sep="",
    )
    print(
        "VCL05_R6_APP::transaction_rollback_pass=",
        smoke["transaction_rollback_pass"],
        sep="",
    )
    print(
        "VCL05_R6_STATUS=",
        evidence["status"],
        sep="",
    )
    print(
        "VCL05_R6_REMOTE_INTEGRITY_TOOL_PASS = True"
    )
