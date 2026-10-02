from __future__ import annotations

from decimal import Decimal
from pathlib import Path
from urllib.parse import urlsplit
import hashlib
import json
import os
import sqlite3
from typing import Any

import psycopg
from psycopg import sql


EVIDENCE_VERSION = "VCL05_DATA_COPY_V1"
BATCH_SIZE = 500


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


def sqlite_ident(value: str) -> str:
    return '"' + value.replace('"', '""') + '"'


def readonly_sqlite(path: Path) -> sqlite3.Connection:
    uri = "file:" + path.resolve().as_posix() + "?mode=ro"
    conn = sqlite3.connect(uri, uri=True)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA query_only=ON")
    conn.execute("BEGIN")
    return conn


def load_contract(root: Path) -> dict[str, Any]:
    base = root / "migration" / "vcl05"

    source = json.loads(
        (base / "canonical_source.json").read_text(
            encoding="utf-8"
        )
    )
    sqlite_manifest = json.loads(
        (base / "sqlite_schema_manifest.json").read_text(
            encoding="utf-8"
        )
    )
    postgres_manifest = json.loads(
        (base / "postgres_schema_manifest.json").read_text(
            encoding="utf-8"
        )
    )
    schema_apply = json.loads(
        (base / "supabase_schema_apply.json").read_text(
            encoding="utf-8"
        )
    )

    if source["table_count"] != 114:
        raise RuntimeError("SOURCE_TABLE_COUNT_INVALID")

    if source["total_row_count"] != 24379:
        raise RuntimeError("SOURCE_ROW_COUNT_INVALID")

    if schema_apply["remote_table_count"] != 114:
        raise RuntimeError("REMOTE_SCHEMA_NOT_114_TABLES")

    if schema_apply["remote_nonzero_table_count"] != 0:
        raise RuntimeError("REMOTE_SCHEMA_WAS_NOT_EMPTY_AT_R4")

    pg_tables = {
        table["name"]: table
        for table in postgres_manifest["tables"]
    }

    return {
        "source": source,
        "sqlite_manifest": sqlite_manifest,
        "postgres_manifest": postgres_manifest,
        "pg_tables": pg_tables,
    }


def convert_value(
    value: Any,
    postgres_type: str,
) -> Any:
    if value is None:
        return None

    if postgres_type == "BOOLEAN":
        if isinstance(value, bool):
            return value

        if isinstance(value, (int, float)):
            if value == 0:
                return False
            if value == 1:
                return True

        text = str(value).strip().lower()

        if text in {"0", "false", "f", "no", "n"}:
            return False

        if text in {"1", "true", "t", "yes", "y"}:
            return True

        raise ValueError(
            f"BOOLEAN_VALUE_NOT_PORTABLE:{value!r}"
        )

    if postgres_type == "BIGINT":
        return int(value)

    if postgres_type == "DOUBLE PRECISION":
        return float(value)

    if postgres_type == "NUMERIC":
        return Decimal(str(value))

    if postgres_type == "BYTEA":
        if isinstance(value, memoryview):
            return bytes(value)

        if isinstance(value, (bytes, bytearray)):
            return bytes(value)

        raise ValueError(
            f"BYTEA_VALUE_NOT_PORTABLE:{type(value).__name__}"
        )

    return value


def remote_table_names(cur) -> list[str]:
    cur.execute(
        "SELECT table_name "
        "FROM information_schema.tables "
        "WHERE table_schema = 'public' "
        "AND table_type = 'BASE TABLE' "
        "ORDER BY table_name"
    )
    return [row[0] for row in cur.fetchall()]


def remote_row_counts(
    cur,
    tables: list[str],
) -> dict[str, int]:
    result: dict[str, int] = {}

    for table in tables:
        query = sql.SQL(
            "SELECT COUNT(*) FROM public.{}"
        ).format(sql.Identifier(table))
        cur.execute(query)
        result[table] = int(cur.fetchone()[0])

    return result


def fetch_fk_contracts(cur) -> list[dict[str, str]]:
    cur.execute(
        "SELECT "
        "c.conrelid::regclass::text AS table_name, "
        "c.conname, "
        "pg_get_constraintdef(c.oid, true) AS definition "
        "FROM pg_constraint c "
        "JOIN pg_namespace n "
        "ON n.oid = c.connamespace "
        "WHERE n.nspname = 'public' "
        "AND c.contype = 'f' "
        "ORDER BY c.conrelid::regclass::text, c.conname"
    )

    return [
        {
            "table": row[0].split(".")[-1].strip('"'),
            "name": row[1],
            "definition": row[2],
        }
        for row in cur.fetchall()
    ]


def drop_foreign_keys(
    cur,
    contracts: list[dict[str, str]],
) -> None:
    for item in contracts:
        cur.execute(
            sql.SQL(
                "ALTER TABLE public.{} DROP CONSTRAINT {}"
            ).format(
                sql.Identifier(item["table"]),
                sql.Identifier(item["name"]),
            )
        )


def restore_foreign_keys(
    cur,
    contracts: list[dict[str, str]],
) -> None:
    for item in contracts:
        statement = sql.SQL(
            "ALTER TABLE public.{} "
            "ADD CONSTRAINT {} {}"
        ).format(
            sql.Identifier(item["table"]),
            sql.Identifier(item["name"]),
            sql.SQL(item["definition"]),
        )
        cur.execute(statement)


def source_rows(
    conn: sqlite3.Connection,
    table: str,
    columns: list[str],
):
    quoted_columns = ", ".join(
        sqlite_ident(column)
        for column in columns
    )

    query = (
        f"SELECT {quoted_columns} "
        f"FROM {sqlite_ident(table)}"
    )

    return conn.execute(query)


def insert_table(
    sqlite_conn: sqlite3.Connection,
    pg_cur,
    table: dict[str, Any],
) -> int:
    table_name = table["name"]
    columns = [
        column["name"]
        for column in table["columns"]
    ]

    type_map = {
        column["name"]: column["postgres_type_plan"]
        for column in table["columns"]
    }

    source_cursor = source_rows(
        sqlite_conn,
        table_name,
        columns,
    )

    insert_sql = sql.SQL(
        "INSERT INTO public.{} ({}) VALUES ({})"
    ).format(
        sql.Identifier(table_name),
        sql.SQL(", ").join(
            sql.Identifier(column)
            for column in columns
        ),
        sql.SQL(", ").join(
            sql.Placeholder()
            for _ in columns
        ),
    )

    copied = 0
    batch: list[tuple[Any, ...]] = []

    for row in source_cursor:
        converted = tuple(
            convert_value(
                row[column],
                type_map[column],
            )
            for column in columns
        )

        batch.append(converted)

        if len(batch) >= BATCH_SIZE:
            pg_cur.executemany(insert_sql, batch)
            copied += len(batch)
            batch.clear()

    if batch:
        pg_cur.executemany(insert_sql, batch)
        copied += len(batch)

    return copied


def sync_identity_sequences(cur) -> list[dict[str, object]]:
    cur.execute(
        "SELECT table_name, column_name "
        "FROM information_schema.columns "
        "WHERE table_schema = 'public' "
        "AND is_identity = 'YES' "
        "ORDER BY table_name, ordinal_position"
    )

    identities = cur.fetchall()
    results = []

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
            results.append(
                {
                    "table": table,
                    "column": column,
                    "sequence_found": False,
                    "max_value": None,
                    "setval_applied": False,
                }
            )
            continue

        query = sql.SQL(
            "SELECT MAX({}) FROM public.{}"
        ).format(
            sql.Identifier(column),
            sql.Identifier(table),
        )
        cur.execute(query)
        max_value = cur.fetchone()[0]

        applied = False

        if max_value is not None and int(max_value) > 0:
            cur.execute(
                "SELECT setval(%s::regclass, %s, true)",
                (sequence_name, int(max_value)),
            )
            applied = True

        results.append(
            {
                "table": table,
                "column": column,
                "sequence_found": True,
                "max_value": (
                    int(max_value)
                    if max_value is not None
                    else None
                ),
                "setval_applied": applied,
            }
        )

    return results


def copy_data(root: Path, url: str) -> dict[str, Any]:
    meta = classify_connection(url)

    if meta["mode"] not in {
        "DIRECT",
        "SESSION_POOLER",
        "SUPABASE_5432_OTHER",
    }:
        raise RuntimeError(
            "DATA_COPY_CONNECTION_MODE_NOT_ALLOWED"
        )

    contract = load_contract(root)
    source_db = root / contract["source"]["relative_path"]

    sqlite_conn = readonly_sqlite(source_db)

    try:
        source_table_counts = {
            table["name"]: int(table["row_count"])
            for table in contract["sqlite_manifest"]["tables"]
        }

        source_total = sum(source_table_counts.values())

        if source_total != 24379:
            raise RuntimeError(
                f"SOURCE_SNAPSHOT_ROW_COUNT_INVALID:{source_total}"
            )

        with psycopg.connect(
            url,
            connect_timeout=15,
            sslmode="require",
            autocommit=False,
        ) as pg_conn:
            parameters = pg_conn.info.get_parameters()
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

            try:
                with pg_conn.cursor() as cur:
                    tables = remote_table_names(cur)

                    expected_tables = sorted(
                        source_table_counts
                    )

                    if tables != expected_tables:
                        raise RuntimeError(
                            "REMOTE_TABLE_SET_MISMATCH"
                        )

                    before_counts = remote_row_counts(
                        cur,
                        tables,
                    )

                    nonzero_before = {
                        table: count
                        for table, count in before_counts.items()
                        if count != 0
                    }

                    if nonzero_before:
                        raise RuntimeError(
                            "REMOTE_DATA_NOT_EMPTY_BEFORE_COPY:"
                            + json.dumps(
                                nonzero_before,
                                sort_keys=True,
                            )
                        )

                    fk_contracts = fetch_fk_contracts(cur)

                    if len(fk_contracts) != 60:
                        raise RuntimeError(
                            f"REMOTE_FK_COUNT_BEFORE_INVALID:"
                            f"{len(fk_contracts)}"
                        )

                    drop_foreign_keys(
                        cur,
                        fk_contracts,
                    )

                    copied_by_table: dict[str, int] = {}

                    for table in contract["postgres_manifest"]["tables"]:
                        expected_count = source_table_counts[
                            table["name"]
                        ]

                        if expected_count == 0:
                            copied_by_table[
                                table["name"]
                            ] = 0
                            continue

                        copied = insert_table(
                            sqlite_conn,
                            cur,
                            table,
                        )

                        copied_by_table[
                            table["name"]
                        ] = copied

                        if copied != expected_count:
                            raise RuntimeError(
                                "TABLE_COPY_COUNT_MISMATCH:"
                                f"{table['name']}:"
                                f"expected={expected_count}:"
                                f"copied={copied}"
                            )

                    identity_sync = sync_identity_sequences(
                        cur
                    )

                    restore_foreign_keys(
                        cur,
                        fk_contracts,
                    )

                    cur.execute(
                        "SELECT COUNT(*) "
                        "FROM information_schema.table_constraints "
                        "WHERE constraint_schema = 'public' "
                        "AND constraint_type = 'FOREIGN KEY'"
                    )
                    fk_after = int(cur.fetchone()[0])

                    if fk_after != 60:
                        raise RuntimeError(
                            f"REMOTE_FK_COUNT_AFTER_INVALID:{fk_after}"
                        )

                    after_counts = remote_row_counts(
                        cur,
                        tables,
                    )

                    mismatches = {
                        table: {
                            "source": source_table_counts[table],
                            "target": after_counts[table],
                        }
                        for table in tables
                        if (
                            source_table_counts[table]
                            != after_counts[table]
                        )
                    }

                    if mismatches:
                        raise RuntimeError(
                            "ROW_RECONCILIATION_MISMATCH:"
                            + json.dumps(
                                mismatches,
                                sort_keys=True,
                            )
                        )

                    target_total = sum(
                        after_counts.values()
                    )

                    if target_total != 24379:
                        raise RuntimeError(
                            f"TARGET_TOTAL_ROW_COUNT_INVALID:"
                            f"{target_total}"
                        )

                    pg_conn.commit()

            except Exception:
                pg_conn.rollback()
                raise

    finally:
        sqlite_conn.rollback()
        sqlite_conn.close()

    nonzero_tables = [
        {
            "table": table,
            "rows": count,
        }
        for table, count in sorted(
            source_table_counts.items()
        )
        if count > 0
    ]

    return {
        "evidence_version": EVIDENCE_VERSION,
        "connection_mode": meta["mode"],
        "connection_port": meta["port"],
        "target_host_sha256": meta["host_sha256"],
        "client_ssl_mode": client_ssl_mode,
        "client_ssl_required": True,
        "source_table_count": 114,
        "source_total_rows": 24379,
        "target_table_count": 114,
        "target_total_rows": 24379,
        "nonzero_table_count": len(nonzero_tables),
        "nonzero_tables": nonzero_tables,
        "row_count_mismatch_count": 0,
        "foreign_keys_temporarily_dropped": 60,
        "foreign_keys_restored": 60,
        "identity_column_count": len(identity_sync),
        "identity_sequences": identity_sync,
        "single_postgres_transaction": True,
        "source_sqlite_read_only": True,
        "credentials_included": False,
        "schema_definition_changed": False,
        "data_mutated": True,
        "network_used": True,
        "status": "DATA_COPIED_RECONCILED",
    }


def write_evidence(
    root: Path,
    evidence: dict[str, Any],
) -> None:
    path = (
        root
        / "migration"
        / "vcl05"
        / "supabase_data_copy.json"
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
    url = os.environ.get("VCL05_DB_URL", "")

    if not url:
        raise SystemExit("VCL05_DB_URL_NOT_SET")

    evidence = copy_data(root, url)
    write_evidence(root, evidence)

    print(
        "VCL05_R5_REMOTE::source_total_rows=",
        evidence["source_total_rows"],
        sep="",
    )
    print(
        "VCL05_R5_REMOTE::target_total_rows=",
        evidence["target_total_rows"],
        sep="",
    )
    print(
        "VCL05_R5_REMOTE::nonzero_table_count=",
        evidence["nonzero_table_count"],
        sep="",
    )
    print(
        "VCL05_R5_REMOTE::row_count_mismatch_count=",
        evidence["row_count_mismatch_count"],
        sep="",
    )
    print(
        "VCL05_R5_REMOTE::foreign_keys_restored=",
        evidence["foreign_keys_restored"],
        sep="",
    )
    print(
        "VCL05_R5_REMOTE::identity_column_count=",
        evidence["identity_column_count"],
        sep="",
    )
    print(
        "VCL05_R5_REMOTE::status=",
        evidence["status"],
        sep="",
    )
    print("VCL05_R5_DATA_COPY_TOOL_PASS = True")
