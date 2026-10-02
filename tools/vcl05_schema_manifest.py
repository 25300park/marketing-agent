"""VCL-05 schema manifest generator.

Read-only source inspection only.
No PostgreSQL connection.
No schema/data mutation.
No credentials are read or written.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import hashlib
import json
import sqlite3
from typing import Any


CANONICAL_DB_RELATIVE_PATH = "marketing_agent_memory.db"
MANIFEST_VERSION = "VCL05_SCHEMA_MANIFEST_V1"


def _quote_identifier(value: str) -> str:
    return '"' + value.replace('"', '""') + '"'


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _stable_hash(payload: Any) -> str:
    raw = json.dumps(
        payload,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
    ).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def _sqlite_affinity(declared_type: str) -> str:
    token = (declared_type or "").upper()

    if "INT" in token:
        return "INTEGER"
    if any(part in token for part in ("CHAR", "CLOB", "TEXT")):
        return "TEXT"
    if "BLOB" in token or not token:
        return "BLOB"
    if any(part in token for part in ("REAL", "FLOA", "DOUB")):
        return "REAL"
    return "NUMERIC"


def _postgres_type_plan(
    declared_type: str,
    *,
    pk_position: int,
) -> dict[str, Any]:
    raw = (declared_type or "").strip()
    upper = raw.upper()
    affinity = _sqlite_affinity(raw)

    if "BOOL" in upper:
        pg_type = "BOOLEAN"
    elif "TIMESTAMP" in upper or "DATETIME" in upper:
        pg_type = "TIMESTAMP"
    elif upper == "DATE" or upper.endswith(" DATE"):
        pg_type = "DATE"
    elif "INT" in upper:
        pg_type = "BIGINT"
    elif any(part in upper for part in ("REAL", "FLOA", "DOUB")):
        pg_type = "DOUBLE PRECISION"
    elif any(part in upper for part in ("NUMERIC", "DECIMAL")):
        pg_type = "NUMERIC"
    elif "BLOB" in upper:
        pg_type = "BYTEA"
    else:
        pg_type = "TEXT"

    return {
        "sqlite_declared_type": raw,
        "sqlite_affinity": affinity,
        "postgres_type_plan": pg_type,
        "identity_candidate": bool(
            pk_position > 0 and affinity == "INTEGER"
        ),
    }


def _readonly_connection(db_path: Path) -> sqlite3.Connection:
    uri = "file:" + db_path.resolve().as_posix() + "?mode=ro"
    conn = sqlite3.connect(uri, uri=True)
    conn.row_factory = sqlite3.Row
    return conn


def _table_names(conn: sqlite3.Connection) -> list[str]:
    return [
        row["name"]
        for row in conn.execute(
            "SELECT name "
            "FROM sqlite_master "
            "WHERE type='table' "
            "AND name NOT LIKE 'sqlite_%' "
            "ORDER BY name"
        ).fetchall()
    ]


def _columns(
    conn: sqlite3.Connection,
    table: str,
) -> list[dict[str, Any]]:
    rows = conn.execute(
        f"PRAGMA table_info({_quote_identifier(table)})"
    ).fetchall()

    result = []

    for row in rows:
        result.append(
            {
                "cid": int(row["cid"]),
                "name": row["name"],
                "declared_type": row["type"] or "",
                "not_null": bool(row["notnull"]),
                "default_sql": row["dflt_value"],
                "pk_position": int(row["pk"]),
            }
        )

    return result


def _foreign_keys(
    conn: sqlite3.Connection,
    table: str,
) -> list[dict[str, Any]]:
    rows = conn.execute(
        f"PRAGMA foreign_key_list({_quote_identifier(table)})"
    ).fetchall()

    return [
        {
            "id": int(row["id"]),
            "seq": int(row["seq"]),
            "referenced_table": row["table"],
            "from_column": row["from"],
            "to_column": row["to"],
            "on_update": row["on_update"],
            "on_delete": row["on_delete"],
            "match": row["match"],
        }
        for row in rows
    ]


def _indexes(
    conn: sqlite3.Connection,
    table: str,
) -> list[dict[str, Any]]:
    rows = conn.execute(
        f"PRAGMA index_list({_quote_identifier(table)})"
    ).fetchall()

    result = []

    for row in rows:
        name = row["name"]
        info_rows = conn.execute(
            f"PRAGMA index_info({_quote_identifier(name)})"
        ).fetchall()

        result.append(
            {
                "name": name,
                "unique": bool(row["unique"]),
                "origin": row["origin"],
                "partial": bool(row["partial"]),
                "columns": [
                    info["name"]
                    for info in info_rows
                    if info["name"] is not None
                ],
            }
        )

    return result


def _create_sql(
    conn: sqlite3.Connection,
    table: str,
) -> str:
    row = conn.execute(
        "SELECT sql FROM sqlite_master "
        "WHERE type='table' AND name=?",
        (table,),
    ).fetchone()

    if row is None:
        raise RuntimeError(f"TABLE_DDL_NOT_FOUND:{table}")

    return row["sql"] or ""


def _row_count(
    conn: sqlite3.Connection,
    table: str,
) -> int:
    quoted = _quote_identifier(table)
    return int(
        conn.execute(
            f"SELECT COUNT(*) FROM {quoted}"
        ).fetchone()[0]
    )


def _schema_object_inventory(
    conn: sqlite3.Connection,
) -> list[dict[str, Any]]:
    rows = conn.execute(
        "SELECT type, name, tbl_name, sql "
        "FROM sqlite_master "
        "WHERE name NOT LIKE 'sqlite_%' "
        "ORDER BY type, name"
    ).fetchall()

    return [
        {
            "type": row["type"],
            "name": row["name"],
            "table_name": row["tbl_name"],
            "sql": row["sql"],
        }
        for row in rows
    ]


def build_manifests(
    root: Path,
) -> tuple[dict[str, Any], dict[str, Any], dict[str, Any]]:
    db_path = root / CANONICAL_DB_RELATIVE_PATH

    if not db_path.exists():
        raise FileNotFoundError(db_path)

    conn = _readonly_connection(db_path)

    try:
        integrity = conn.execute(
            "PRAGMA integrity_check"
        ).fetchall()
        integrity_values = [row[0] for row in integrity]

        fk_check = conn.execute(
            "PRAGMA foreign_key_check"
        ).fetchall()

        tables = _table_names(conn)
        table_manifests = []
        total_rows = 0

        for table in tables:
            columns = _columns(conn, table)
            foreign_keys = _foreign_keys(conn, table)
            indexes = _indexes(conn, table)
            row_count = _row_count(conn, table)
            total_rows += row_count

            table_manifests.append(
                {
                    "name": table,
                    "row_count": row_count,
                    "columns": columns,
                    "foreign_keys": foreign_keys,
                    "indexes": indexes,
                    "sqlite_create_sql": _create_sql(
                        conn,
                        table,
                    ),
                }
            )

        schema_objects = _schema_object_inventory(conn)

        schema_hash_payload = [
            {
                "name": item["name"],
                "columns": item["columns"],
                "foreign_keys": item["foreign_keys"],
                "indexes": item["indexes"],
                "sqlite_create_sql": item[
                    "sqlite_create_sql"
                ],
            }
            for item in table_manifests
        ]

        data_count_payload = [
            {
                "name": item["name"],
                "row_count": item["row_count"],
            }
            for item in table_manifests
        ]

        source_manifest = {
            "manifest_version": MANIFEST_VERSION,
            "authority": "CANONICAL_SQLITE_SOURCE",
            "relative_path": CANONICAL_DB_RELATIVE_PATH,
            "file_sha256": _sha256_file(db_path),
            "file_size_bytes": db_path.stat().st_size,
            "table_count": len(tables),
            "total_row_count": total_rows,
            "integrity_check": integrity_values,
            "foreign_key_violation_count": len(fk_check),
            "schema_fingerprint": _stable_hash(
                schema_hash_payload
            ),
            "row_count_fingerprint": _stable_hash(
                data_count_payload
            ),
            "selection_basis": {
                "root_database": True,
                "current_schema_table_count": len(tables),
                "current_total_row_count": total_rows,
                "backup_or_validation_copy": False,
            },
        }

        sqlite_manifest = {
            "manifest_version": MANIFEST_VERSION,
            "source": source_manifest,
            "tables": table_manifests,
            "schema_objects": schema_objects,
        }

        postgres_tables = []

        for table in table_manifests:
            planned_columns = []

            for column in table["columns"]:
                plan = _postgres_type_plan(
                    column["declared_type"],
                    pk_position=column["pk_position"],
                )

                planned_columns.append(
                    {
                        "name": column["name"],
                        "source": column,
                        **plan,
                        "requires_default_review": (
                            column["default_sql"] is not None
                        ),
                    }
                )

            dependencies = sorted(
                {
                    fk["referenced_table"]
                    for fk in table["foreign_keys"]
                    if fk["referenced_table"]
                }
            )

            postgres_tables.append(
                {
                    "name": table["name"],
                    "source_row_count": table["row_count"],
                    "columns": planned_columns,
                    "foreign_keys": table["foreign_keys"],
                    "indexes": table["indexes"],
                    "dependency_tables": dependencies,
                    "requires_identity_review": any(
                        col["identity_candidate"]
                        for col in planned_columns
                    ),
                    "requires_default_review": any(
                        col["requires_default_review"]
                        for col in planned_columns
                    ),
                    "executable_ddl_generated": False,
                }
            )

        postgres_manifest = {
            "manifest_version": MANIFEST_VERSION,
            "target": "POSTGRESQL_SUPABASE",
            "source_schema_fingerprint": source_manifest[
                "schema_fingerprint"
            ],
            "source_table_count": len(tables),
            "source_total_row_count": total_rows,
            "tables": postgres_tables,
            "status": "PLAN_ONLY_NOT_APPLIED",
            "network_used": False,
            "credentials_included": False,
            "schema_mutated": False,
            "data_mutated": False,
            "next_gate": (
                "EXECUTABLE_POSTGRES_DDL_GENERATION_AND_VALIDATION"
            ),
        }

        return (
            source_manifest,
            sqlite_manifest,
            postgres_manifest,
        )

    finally:
        conn.close()


def write_manifests(root: Path) -> None:
    out_dir = root / "migration" / "vcl05"
    out_dir.mkdir(parents=True, exist_ok=True)

    source, sqlite_schema, postgres_schema = build_manifests(
        root
    )

    outputs = {
        "canonical_source.json": source,
        "sqlite_schema_manifest.json": sqlite_schema,
        "postgres_schema_manifest.json": postgres_schema,
    }

    for filename, payload in outputs.items():
        path = out_dir / filename
        path.write_text(
            json.dumps(
                payload,
                ensure_ascii=False,
                indent=2,
                sort_keys=True,
            )
            + "\n",
            encoding="utf-8",
            newline="\n",
        )


if __name__ == "__main__":
    write_manifests(Path.cwd())
