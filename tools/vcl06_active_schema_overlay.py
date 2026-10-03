from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path
import argparse
import ast
import hashlib
import json
import re
import shutil
import sqlite3
import tempfile


EXPECTED_REGISTRY_TARGETS = 32
EXPECTED_BASE_TABLES = 114
EXPECTED_OVERLAY_TABLES = 55
EXPECTED_TARGET_TABLES = 169

ROOT = Path(__file__).resolve().parents[1]
SOURCE_DB = ROOT / "marketing_agent_memory.db"
REGISTRY = ROOT / "store_migration_registry.py"
BASE_POSTGRES_SCHEMA = ROOT / "migration" / "vcl05" / "postgres_schema.sql"

CREATE_NAME_RE = re.compile(
    r"""
    \bCREATE\s+TABLE
    (?:\s+IF\s+NOT\s+EXISTS)?
    \s+
    (?:
        public\.
    )?
    ["`]?
    (?!IF\b)
    ([A-Za-z_][A-Za-z0-9_]*)
    ["`]?
    """,
    flags=re.I | re.X,
)

CREATE_HEAD_RE = re.compile(
    r"""
    \bCREATE\s+TABLE
    (?:\s+IF\s+NOT\s+EXISTS)?
    \s+
    (?:
        public\.
    )?
    ["`]?
    (?!IF\b)
    ([A-Za-z_][A-Za-z0-9_]*)
    ["`]?
    \s*
    \(
    """,
    flags=re.I | re.X,
)

CREATE_INDEX_RE = re.compile(
    r"""
    \bCREATE\s+
    (UNIQUE\s+)?
    INDEX
    (?:\s+IF\s+NOT\s+EXISTS)?
    \s+
    ["`]?
    ([A-Za-z_][A-Za-z0-9_]*)
    ["`]?
    \s+ON\s+
    ["`]?
    ([A-Za-z_][A-Za-z0-9_]*)
    ["`]?
    \s*
    \(
    ([^)]+)
    \)
    """,
    flags=re.I | re.X | re.S,
)

TARGET_RE = re.compile(
    r"""
    StoreMigrationTarget\(
        \s*["']([^"']+\.py)["']
        \s*,\s*
        ([A-Za-z_][A-Za-z0-9_]*)
        \s*,\s*
        ([A-Za-z_][A-Za-z0-9_]*)
    """,
    flags=re.X,
)


def qident(value: str) -> str:
    return '"' + str(value).replace('"', '""') + '"'


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def file_sha256(path: Path) -> str:
    return sha256_bytes(path.read_bytes())


def declared_table_names(text: str) -> set[str]:
    return {
        m.group(1)
        for m in CREATE_NAME_RE.finditer(text)
    }


def sql_string_literals(path: Path) -> list[tuple[int, str]]:
    text = path.read_text(encoding="utf-8", errors="replace")
    tree = ast.parse(text)
    out: list[tuple[int, str]] = []

    for node in ast.walk(tree):
        if isinstance(node, ast.Constant) and isinstance(node.value, str):
            if (
                "CREATE TABLE" in node.value.upper()
                or "CREATE INDEX" in node.value.upper()
                or "CREATE UNIQUE INDEX" in node.value.upper()
            ):
                out.append((int(getattr(node, "lineno", 0) or 0), node.value))

        elif isinstance(node, ast.JoinedStr):
            chunks: list[str] = []
            dynamic = False

            for value in node.values:
                if isinstance(value, ast.Constant) and isinstance(value.value, str):
                    chunks.append(value.value)
                else:
                    dynamic = True
                    break

            if dynamic:
                continue

            joined = "".join(chunks)
            upper = joined.upper()

            if (
                "CREATE TABLE" in upper
                or "CREATE INDEX" in upper
                or "CREATE UNIQUE INDEX" in upper
            ):
                out.append((int(getattr(node, "lineno", 0) or 0), joined))

    return out


def extract_balanced_create_statements(sql: str) -> list[tuple[str, str]]:
    results: list[tuple[str, str]] = []
    pos = 0

    while True:
        match = CREATE_HEAD_RE.search(sql, pos)
        if not match:
            break

        table = match.group(1)
        open_paren = match.end() - 1
        depth = 0
        quote: str | None = None
        i = open_paren
        close_paren: int | None = None

        while i < len(sql):
            ch = sql[i]

            if quote is not None:
                if ch == quote:
                    if i + 1 < len(sql) and sql[i + 1] == quote:
                        i += 2
                        continue
                    quote = None
                i += 1
                continue

            if ch in ("'", '"'):
                quote = ch
                i += 1
                continue

            if ch == "(":
                depth += 1
            elif ch == ")":
                depth -= 1
                if depth == 0:
                    close_paren = i
                    break

            i += 1

        if close_paren is None:
            pos = match.end()
            continue

        end = close_paren + 1

        while end < len(sql) and sql[end].isspace():
            end += 1

        if end < len(sql) and sql[end] == ";":
            end += 1

        statement = sql[match.start():end].strip()
        if not statement.endswith(";"):
            statement += ";"

        results.append((table, statement))
        pos = end

    return results


def extract_explicit_indexes(sql: str) -> list[dict]:
    out: list[dict] = []

    for match in CREATE_INDEX_RE.finditer(sql):
        unique = bool(match.group(1))
        name = match.group(2)
        table = match.group(3)
        raw_cols = match.group(4)

        columns = []
        safe = True

        for raw in raw_cols.split(","):
            value = raw.strip().strip('"`[] ')
            if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", value):
                safe = False
                break
            columns.append(value)

        if safe and columns:
            out.append(
                {
                    "name": name,
                    "table": table,
                    "unique": unique,
                    "columns": columns,
                }
            )

    return out


def map_type(declared: str) -> str:
    value = (declared or "").strip().upper()

    if not value:
        return "TEXT"
    if "INT" in value:
        return "BIGINT"
    if any(token in value for token in ("CHAR", "CLOB", "TEXT")):
        return "TEXT"
    if "BLOB" in value:
        return "BYTEA"
    if any(token in value for token in ("REAL", "FLOA", "DOUB")):
        return "REAL"
    if any(token in value for token in ("NUMERIC", "DECIMAL")):
        return "NUMERIC"
    if "BOOL" in value:
        return "BOOLEAN"
    if "DATE" in value or "TIME" in value:
        return "TEXT"

    return "TEXT"


def map_default(value: str | None) -> str | None:
    if value is None:
        return None

    raw = str(value).strip()

    if not raw:
        return None

    normalized = raw.upper()

    if normalized in {
        "CURRENT_TIMESTAMP",
        "CURRENT_DATE",
        "CURRENT_TIME",
        "NULL",
        "TRUE",
        "FALSE",
    }:
        return normalized

    if re.fullmatch(r"[-+]?\d+(?:\.\d+)?", raw):
        return raw

    if (
        (raw.startswith("'") and raw.endswith("'"))
        or (raw.startswith('"') and raw.endswith('"'))
    ):
        if raw.startswith('"'):
            return "'" + raw[1:-1].replace("'", "''") + "'"
        return raw

    lowered = raw.lower().replace(" ", "")

    if lowered in {
        "datetime('now')",
        "(datetime('now'))",
        "strftime('%y-%m-%dt%h:%m:%f','now')",
    }:
        return "CURRENT_TIMESTAMP"

    raise RuntimeError(f"UNSUPPORTED_SQLITE_DEFAULT:{raw}")


def extract_checks(create_sql: str) -> list[str]:
    checks: list[str] = []
    pattern = re.compile(r"\bCHECK\s*\(", flags=re.I)

    pos = 0

    while True:
        match = pattern.search(create_sql, pos)
        if not match:
            break

        open_paren = create_sql.find("(", match.start())
        depth = 0
        quote: str | None = None
        i = open_paren
        close_paren: int | None = None

        while i < len(create_sql):
            ch = create_sql[i]

            if quote is not None:
                if ch == quote:
                    if i + 1 < len(create_sql) and create_sql[i + 1] == quote:
                        i += 2
                        continue
                    quote = None
                i += 1
                continue

            if ch in ("'", '"'):
                quote = ch
            elif ch == "(":
                depth += 1
            elif ch == ")":
                depth -= 1
                if depth == 0:
                    close_paren = i
                    break

            i += 1

        if close_paren is None:
            raise RuntimeError("UNBALANCED_CHECK_CONSTRAINT")

        expr = create_sql[open_paren + 1:close_paren].strip()
        checks.append(expr)
        pos = close_paren + 1

    return checks


@dataclass(frozen=True)
class OverlayModel:
    targets: list[dict]
    base_tables: set[str]
    active_tables: set[str]
    gap_tables: set[str]
    owners: dict[str, set[str]]
    source_statements: dict[str, tuple[str, int, str]]
    explicit_indexes: list[dict]
    table_meta: dict[str, dict]
    sql_text: str
    manifest: dict


def build_model() -> OverlayModel:
    if not SOURCE_DB.is_file():
        raise RuntimeError("CANONICAL_SQLITE_DB_MISSING")
    if not REGISTRY.is_file():
        raise RuntimeError("STORE_MIGRATION_REGISTRY_MISSING")
    if not BASE_POSTGRES_SCHEMA.is_file():
        raise RuntimeError("BASE_POSTGRES_SCHEMA_MISSING")

    registry_text = REGISTRY.read_text(encoding="utf-8", errors="replace")

    targets = [
        {
            "file": m.group(1),
            "state": m.group(2),
            "status": m.group(3),
        }
        for m in TARGET_RE.finditer(registry_text)
    ]

    if len(targets) != EXPECTED_REGISTRY_TARGETS:
        raise RuntimeError(
            f"REGISTRY_TARGET_COUNT_CHANGED:{len(targets)}"
        )

    base_tables = declared_table_names(
        BASE_POSTGRES_SCHEMA.read_text(encoding="utf-8", errors="replace")
    )

    if len(base_tables) != EXPECTED_BASE_TABLES:
        raise RuntimeError(
            f"BASE_POSTGRES_TABLE_COUNT_CHANGED:{len(base_tables)}"
        )

    active_tables: set[str] = set()
    owners: dict[str, set[str]] = defaultdict(set)
    extracted: dict[str, list[tuple[str, int, str]]] = defaultdict(list)
    explicit_indexes: list[dict] = []

    for target in targets:
        rel = target["file"]
        path = ROOT / rel

        if not path.is_file():
            raise RuntimeError(f"REGISTERED_STORE_MISSING:{rel}")

        source_text = path.read_text(encoding="utf-8", errors="replace")

        for table in declared_table_names(source_text):
            active_tables.add(table)
            owners[table].add(rel)

        for lineno, literal in sql_string_literals(path):
            for table, statement in extract_balanced_create_statements(literal):
                extracted[table].append((rel, lineno, statement))

            for index in extract_explicit_indexes(literal):
                index = dict(index)
                index["owner"] = rel
                index["line"] = lineno
                explicit_indexes.append(index)

    gap_tables = active_tables - base_tables

    if len(gap_tables) != EXPECTED_OVERLAY_TABLES:
        raise RuntimeError(
            f"OVERLAY_TABLE_COUNT_CHANGED:{len(gap_tables)}"
        )

    source_statements: dict[str, tuple[str, int, str]] = {}

    for table in sorted(gap_tables):
        blocks = extracted.get(table, [])

        if not blocks:
            raise RuntimeError(f"MISSING_GAP_DDL:{table}")

        normalized = {
            " ".join(statement.split())
            for _, _, statement in blocks
        }

        if len(normalized) != 1:
            raise RuntimeError(f"AMBIGUOUS_GAP_DDL:{table}")

        source_statements[table] = sorted(
            blocks,
            key=lambda item: (item[0], item[1]),
        )[0]

    temp_dir = Path(tempfile.mkdtemp(prefix="vcl06_overlay_model_"))
    temp_db = temp_dir / "overlay.db"

    try:
        shutil.copy2(SOURCE_DB, temp_db)
        conn = sqlite3.connect(str(temp_db))

        try:
            conn.execute("PRAGMA foreign_keys = OFF")
            conn.execute("BEGIN")

            try:
                for table in sorted(gap_tables):
                    _, _, statement = source_statements[table]
                    conn.execute(statement)
                conn.commit()
            except Exception:
                conn.rollback()
                raise

            current_tables = {
                str(row[0])
                for row in conn.execute(
                    """
                    SELECT name
                    FROM sqlite_master
                    WHERE type='table'
                      AND name NOT LIKE 'sqlite_%'
                    """
                ).fetchall()
            }

            if len(current_tables) != EXPECTED_TARGET_TABLES:
                raise RuntimeError(
                    f"OVERLAY_TARGET_COUNT_NOT_169:{len(current_tables)}"
                )

            table_meta: dict[str, dict] = {}

            for table in sorted(gap_tables):
                create_row = conn.execute(
                    "SELECT sql FROM sqlite_master "
                    "WHERE type='table' AND name=?",
                    (table,),
                ).fetchone()

                if not create_row or not create_row[0]:
                    raise RuntimeError(f"SQLITE_CREATE_SQL_MISSING:{table}")

                create_sql = str(create_row[0])

                columns = []

                for row in conn.execute(
                    f"PRAGMA table_info({qident(table)})"
                ).fetchall():
                    columns.append(
                        {
                            "cid": int(row[0]),
                            "name": str(row[1]),
                            "declared_type": str(row[2] or ""),
                            "notnull": bool(row[3]),
                            "default": row[4],
                            "pk_position": int(row[5] or 0),
                        }
                    )

                foreign_keys_raw = conn.execute(
                    f"PRAGMA foreign_key_list({qident(table)})"
                ).fetchall()

                fk_groups: dict[int, list] = defaultdict(list)

                for row in foreign_keys_raw:
                    fk_groups[int(row[0])].append(row)

                foreign_keys = []

                for fk_id, rows in sorted(fk_groups.items()):
                    rows = sorted(rows, key=lambda r: int(r[1]))
                    foreign_keys.append(
                        {
                            "id": fk_id,
                            "ref_table": str(rows[0][2]),
                            "from_columns": [str(r[3]) for r in rows],
                            "to_columns": [str(r[4]) for r in rows],
                            "on_update": str(rows[0][5] or "NO ACTION"),
                            "on_delete": str(rows[0][6] or "NO ACTION"),
                        }
                    )

                unique_constraints = []

                for idx_row in conn.execute(
                    f"PRAGMA index_list({qident(table)})"
                ).fetchall():
                    index_name = str(idx_row[1])
                    is_unique = bool(idx_row[2])
                    origin = str(idx_row[3] or "")
                    partial = bool(idx_row[4]) if len(idx_row) > 4 else False

                    if partial:
                        continue

                    if not is_unique or origin == "pk":
                        continue

                    cols = [
                        str(r[2])
                        for r in conn.execute(
                            f"PRAGMA index_info({qident(index_name)})"
                        ).fetchall()
                    ]

                    if cols:
                        unique_constraints.append(cols)

                row_count = int(
                    conn.execute(
                        f"SELECT COUNT(*) FROM {qident(table)}"
                    ).fetchone()[0]
                )

                if row_count != 0:
                    raise RuntimeError(
                        f"OVERLAY_TABLE_NOT_EMPTY:{table}:{row_count}"
                    )

                table_meta[table] = {
                    "create_sql": create_sql,
                    "columns": columns,
                    "foreign_keys": foreign_keys,
                    "unique_constraints": unique_constraints,
                    "checks": extract_checks(create_sql),
                }

        finally:
            conn.close()

    finally:
        shutil.rmtree(temp_dir, ignore_errors=True)

    sql_lines = [
        "-- VCL-06 active-store schema overlay",
        "-- Historical VCL-05 base (114 tables) is intentionally preserved.",
        "-- This overlay adds 55 active runtime-store tables for a 169-table target.",
        "-- Generated by tools/vcl06_active_schema_overlay.py",
        "",
    ]

    manifest_tables = []

    for table in sorted(gap_tables):
        meta = table_meta[table]
        columns = meta["columns"]
        pk_columns = [
            col
            for col in sorted(
                columns,
                key=lambda c: c["pk_position"] or 9999,
            )
            if col["pk_position"]
        ]

        single_integer_pk = (
            len(pk_columns) == 1
            and "INT" in pk_columns[0]["declared_type"].upper()
        )

        definitions: list[str] = []

        for col in columns:
            name = col["name"]
            pg_type = map_type(col["declared_type"])
            pieces = [qident(name)]

            is_single_int_pk = (
                single_integer_pk
                and pk_columns[0]["name"] == name
            )

            if is_single_int_pk:
                pieces.append(
                    "BIGINT GENERATED BY DEFAULT AS IDENTITY"
                )
                pieces.append("PRIMARY KEY")
            else:
                pieces.append(pg_type)

                if len(pk_columns) == 1 and pk_columns[0]["name"] == name:
                    pieces.append("PRIMARY KEY")
                elif col["notnull"]:
                    pieces.append("NOT NULL")

                default = map_default(col["default"])
                if default is not None:
                    pieces.extend(["DEFAULT", default])

            definitions.append("    " + " ".join(pieces))

        if len(pk_columns) > 1:
            definitions.append(
                "    PRIMARY KEY ("
                + ", ".join(qident(c["name"]) for c in pk_columns)
                + ")"
            )

        for unique_cols in meta["unique_constraints"]:
            definitions.append(
                "    UNIQUE ("
                + ", ".join(qident(c) for c in unique_cols)
                + ")"
            )

        for check_expr in meta["checks"]:
            definitions.append(
                "    CHECK (" + check_expr + ")"
            )

        sql_lines.append(
            f"CREATE TABLE IF NOT EXISTS public.{qident(table)} ("
        )
        sql_lines.append(",\n".join(definitions))
        sql_lines.append(");")
        sql_lines.append("")

        owner, line, source_statement = source_statements[table]

        manifest_tables.append(
            {
                "table": table,
                "owner": owner,
                "source_line": line,
                "source_statement_sha256": sha256_bytes(
                    source_statement.encode("utf-8")
                ),
                "column_count": len(columns),
                "primary_key_columns": [c["name"] for c in pk_columns],
                "foreign_key_count": len(meta["foreign_keys"]),
                "unique_constraint_count": len(meta["unique_constraints"]),
                "check_constraint_count": len(meta["checks"]),
            }
        )

    sql_lines.append("-- Foreign keys are added after all overlay tables exist.")
    sql_lines.append("")

    fk_count = 0

    for table in sorted(gap_tables):
        for fk in table_meta[table]["foreign_keys"]:
            fk_count += 1
            constraint_name = f"vcl06_{table}_fk_{fk_count}"

            sql = (
                f"ALTER TABLE public.{qident(table)} "
                f"ADD CONSTRAINT {qident(constraint_name)} "
                "FOREIGN KEY ("
                + ", ".join(qident(c) for c in fk["from_columns"])
                + ") REFERENCES public."
                + qident(fk["ref_table"])
                + " ("
                + ", ".join(qident(c) for c in fk["to_columns"])
                + ")"
            )

            if fk["on_update"].upper() != "NO ACTION":
                sql += " ON UPDATE " + fk["on_update"].upper()

            if fk["on_delete"].upper() != "NO ACTION":
                sql += " ON DELETE " + fk["on_delete"].upper()

            sql += ";"
            sql_lines.append(sql)

    if fk_count:
        sql_lines.append("")

    overlay_explicit_indexes = []

    seen_index_keys = set()

    for index in explicit_indexes:
        if index["table"] not in gap_tables:
            continue

        key = (
            index["name"],
            index["table"],
            tuple(index["columns"]),
            bool(index["unique"]),
        )

        if key in seen_index_keys:
            continue

        seen_index_keys.add(key)
        overlay_explicit_indexes.append(index)

        unique = "UNIQUE " if index["unique"] else ""

        sql_lines.append(
            f"CREATE {unique}INDEX IF NOT EXISTS {qident(index['name'])} "
            f"ON public.{qident(index['table'])} ("
            + ", ".join(qident(c) for c in index["columns"])
            + ");"
        )

    if overlay_explicit_indexes:
        sql_lines.append("")

    sql_text = "\n".join(sql_lines).rstrip() + "\n"
    sql_sha = sha256_bytes(sql_text.encode("utf-8"))

    manifest = {
        "contract": "VCL06_ACTIVE_STORE_SCHEMA_OVERLAY_V1",
        "historical_base_table_count": EXPECTED_BASE_TABLES,
        "overlay_table_count": EXPECTED_OVERLAY_TABLES,
        "target_table_count": EXPECTED_TARGET_TABLES,
        "registry_target_count": len(targets),
        "base_postgres_schema_sha256": file_sha256(BASE_POSTGRES_SCHEMA),
        "source_sqlite_sha256": file_sha256(SOURCE_DB),
        "overlay_sql_sha256": sql_sha,
        "foreign_key_count": fk_count,
        "explicit_index_count": len(overlay_explicit_indexes),
        "tables": manifest_tables,
    }

    return OverlayModel(
        targets=targets,
        base_tables=base_tables,
        active_tables=active_tables,
        gap_tables=gap_tables,
        owners=owners,
        source_statements=source_statements,
        explicit_indexes=overlay_explicit_indexes,
        table_meta=table_meta,
        sql_text=sql_text,
        manifest=manifest,
    )


def render_manifest(model: OverlayModel) -> str:
    return json.dumps(
        model.manifest,
        indent=2,
        sort_keys=True,
        ensure_ascii=False,
    ) + "\n"


def write_outputs(output_dir: Path) -> tuple[Path, Path]:
    model = build_model()
    output_dir.mkdir(parents=True, exist_ok=True)

    sql_path = output_dir / "active_store_schema_overlay.sql"
    manifest_path = output_dir / "active_store_schema_overlay.json"

    sql_path.write_text(
        model.sql_text,
        encoding="utf-8",
        newline="\n",
    )

    manifest_path.write_text(
        render_manifest(model),
        encoding="utf-8",
        newline="\n",
    )

    return sql_path, manifest_path


def check_outputs(output_dir: Path) -> None:
    model = build_model()

    sql_path = output_dir / "active_store_schema_overlay.sql"
    manifest_path = output_dir / "active_store_schema_overlay.json"

    if not sql_path.is_file() or not manifest_path.is_file():
        raise RuntimeError("VCL06_OVERLAY_OUTPUT_MISSING")

    if sql_path.read_text(encoding="utf-8") != model.sql_text:
        raise RuntimeError("VCL06_OVERLAY_SQL_NOT_DETERMINISTIC")

    if manifest_path.read_text(encoding="utf-8") != render_manifest(model):
        raise RuntimeError("VCL06_OVERLAY_MANIFEST_NOT_DETERMINISTIC")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output-dir",
        default=str(ROOT / "migration" / "vcl06"),
    )
    parser.add_argument(
        "--check",
        action="store_true",
    )

    args = parser.parse_args()
    output_dir = Path(args.output_dir)

    if args.check:
        check_outputs(output_dir)
        model = build_model()
        print("VCL06_R2C6_GENERATOR_CHECK_PASS = True")
        print(
            "VCL06_R2C6_OVERLAY_TABLE_COUNT =",
            len(model.gap_tables),
        )
        print(
            "VCL06_R2C6_TARGET_TABLE_COUNT =",
            len(model.base_tables | model.gap_tables),
        )
        print(
            "VCL06_R2C6_OVERLAY_SQL_SHA256 =",
            model.manifest["overlay_sql_sha256"],
        )
        return 0

    sql_path, manifest_path = write_outputs(output_dir)
    model = build_model()

    print("VCL06_R2C6_OVERLAY_SQL =", sql_path.as_posix())
    print("VCL06_R2C6_OVERLAY_MANIFEST =", manifest_path.as_posix())
    print(
        "VCL06_R2C6_OVERLAY_TABLE_COUNT =",
        len(model.gap_tables),
    )
    print(
        "VCL06_R2C6_TARGET_TABLE_COUNT =",
        len(model.base_tables | model.gap_tables),
    )
    print(
        "VCL06_R2C6_FOREIGN_KEY_COUNT =",
        model.manifest["foreign_key_count"],
    )
    print(
        "VCL06_R2C6_EXPLICIT_INDEX_COUNT =",
        model.manifest["explicit_index_count"],
    )
    print(
        "VCL06_R2C6_OVERLAY_SQL_SHA256 =",
        model.manifest["overlay_sql_sha256"],
    )
    print("VCL06_R2C6_GENERATION_PASS = True")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
