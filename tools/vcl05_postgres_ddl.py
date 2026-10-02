"""Generate deterministic PostgreSQL DDL from the VCL-05 SQLite manifest.

This generator is intentionally offline:
- no PostgreSQL/Supabase connection
- no credentials
- no schema mutation
- no data mutation

Foreign keys are emitted after all tables and unique indexes so cyclic
dependencies do not affect creation order.
"""

from __future__ import annotations

from collections import defaultdict
from pathlib import Path
import hashlib
import json
import re
from typing import Any


DDL_VERSION = "VCL05_POSTGRES_DDL_V1"


def quote_ident(value: str) -> str:
    return '"' + value.replace('"', '""') + '"'


def sql_literal(value: str) -> str:
    return "'" + value.replace("'", "''") + "'"


def stable_name(
    prefix: str,
    *parts: str,
) -> str:
    raw = "_".join(
        [prefix]
        + [
            re.sub(r"[^A-Za-z0-9_]+", "_", part)
            for part in parts
            if part
        ]
    )
    digest = hashlib.sha1(
        raw.encode("utf-8")
    ).hexdigest()[:10]

    if len(raw) <= 52:
        return f"{raw}_{digest}"

    return f"{raw[:52]}_{digest}"


def unwrap_parentheses(value: str) -> str:
    text = value.strip()

    while (
        len(text) >= 2
        and text.startswith("(")
        and text.endswith(")")
    ):
        depth = 0
        balanced = True

        for index, char in enumerate(text):
            if char == "(":
                depth += 1
            elif char == ")":
                depth -= 1

                if depth == 0 and index != len(text) - 1:
                    balanced = False
                    break

        if not balanced or depth != 0:
            break

        text = text[1:-1].strip()

    return text


def translate_default(
    default_sql: str | None,
    postgres_type: str,
) -> tuple[str | None, str | None]:
    if default_sql is None:
        return None, None

    value = unwrap_parentheses(default_sql)
    upper = value.upper()

    if upper == "NULL":
        return "NULL", None

    if upper in {
        "CURRENT_TIMESTAMP",
        "CURRENT_DATE",
        "CURRENT_TIME",
        "LOCALTIMESTAMP",
    }:
        return upper, None

    if re.fullmatch(
        r"[-+]?(?:\d+(?:\.\d*)?|\.\d+)",
        value,
    ):
        if postgres_type == "BOOLEAN":
            if value == "0":
                return "FALSE", None
            if value == "1":
                return "TRUE", None

        return value, None

    if upper in {"TRUE", "FALSE"}:
        return upper, None

    if (
        len(value) >= 2
        and value[0] == "'"
        and value[-1] == "'"
    ):
        return value, None

    if (
        len(value) >= 2
        and value[0] == '"'
        and value[-1] == '"'
    ):
        inner = value[1:-1].replace('""', '"')
        return sql_literal(inner), None

    compact = re.sub(r"\s+", "", value).lower()

    if compact in {
        "datetime('now')",
        'datetime("now")',
        "date('now')",
        'date("now")',
        "time('now')",
        'time("now")',
    }:
        if postgres_type == "DATE":
            return "CURRENT_DATE", None

        return "CURRENT_TIMESTAMP", None

    if (
        compact.startswith("strftime(")
        and ("'now'" in compact or '"now"' in compact)
    ):
        if postgres_type == "TIMESTAMP":
            return "CURRENT_TIMESTAMP", None

        return (
            "TO_CHAR("
            "CURRENT_TIMESTAMP AT TIME ZONE 'UTC', "
            """'YYYY-MM-DD"T"HH24:MI:SS.MS"Z"'"""
            ")",
            None,
        )

    json_match = re.fullmatch(
        r"json\((['\"])(.*?)\1\)",
        value,
        re.I | re.S,
    )

    if json_match:
        return sql_literal(json_match.group(2)), None

    lower_hex_randomblob = re.fullmatch(
        r"lower\s*\(\s*hex\s*\(\s*randomblob\s*\(\s*(\d+)\s*\)\s*\)\s*\)",
        value,
        re.I,
    )

    if lower_hex_randomblob:
        return (
            "MD5(RANDOM()::TEXT || CLOCK_TIMESTAMP()::TEXT)",
            "SEMANTIC_REVIEW_RANDOM_ID",
        )

    return None, f"UNSUPPORTED_DEFAULT:{default_sql}"


def pg_column_type(column: dict[str, Any]) -> str:
    return column["postgres_type_plan"]


def is_single_integer_pk(
    table: dict[str, Any],
    column: dict[str, Any],
) -> bool:
    pk_columns = [
        item
        for item in table["columns"]
        if int(item["source"]["pk_position"]) > 0
    ]

    return (
        len(pk_columns) == 1
        and pk_columns[0]["name"] == column["name"]
        and column["identity_candidate"] is True
    )


def primary_key_columns(
    table: dict[str, Any],
) -> list[str]:
    pairs = [
        (
            int(column["source"]["pk_position"]),
            column["name"],
        )
        for column in table["columns"]
        if int(column["source"]["pk_position"]) > 0
    ]

    return [
        name
        for _, name in sorted(pairs)
    ]


def group_foreign_keys(
    table: dict[str, Any],
) -> list[dict[str, Any]]:
    grouped: dict[int, list[dict[str, Any]]] = defaultdict(list)

    for item in table["foreign_keys"]:
        grouped[int(item["id"])].append(item)

    result = []

    for group_id, rows in sorted(grouped.items()):
        ordered = sorted(
            rows,
            key=lambda item: int(item["seq"]),
        )

        targets = {
            item["referenced_table"]
            for item in ordered
        }

        if len(targets) != 1:
            raise RuntimeError(
                f"FK_TARGET_AMBIGUOUS:{table['name']}:{group_id}"
            )

        to_columns = [
            item["to_column"]
            for item in ordered
        ]

        if any(value is None for value in to_columns) and not all(
            value is None
            for value in to_columns
        ):
            raise RuntimeError(
                f"FK_TARGET_COLUMN_AMBIGUOUS:"
                f"{table['name']}:{group_id}"
            )

        result.append(
            {
                "id": group_id,
                "from_columns": [
                    item["from_column"]
                    for item in ordered
                ],
                "referenced_table": ordered[0][
                    "referenced_table"
                ],
                "to_columns": to_columns,
                "on_update": ordered[0]["on_update"],
                "on_delete": ordered[0]["on_delete"],
                "match": ordered[0]["match"],
            }
        )

    return result


def normalize_fk_action(value: str | None) -> str | None:
    if not value:
        return None

    upper = value.upper()

    if upper in {
        "NO ACTION",
        "RESTRICT",
        "SET NULL",
        "SET DEFAULT",
        "CASCADE",
    }:
        return upper

    return None


def schema_object_map(
    sqlite_manifest: dict[str, Any],
) -> dict[tuple[str, str], dict[str, Any]]:
    return {
        (item["type"], item["name"]): item
        for item in sqlite_manifest["schema_objects"]
    }


def partial_index_where(
    raw_sql: str | None,
) -> str | None:
    if not raw_sql:
        return None

    match = re.search(
        r"\bWHERE\b(.+)$",
        raw_sql,
        re.I | re.S,
    )

    if not match:
        return None

    return match.group(1).strip()


def translate_partial_where(
    where_sql: str | None,
) -> tuple[str | None, str | None]:
    if where_sql is None:
        return None, None

    forbidden = (
        "strftime(",
        "datetime(",
        "julianday(",
        "randomblob(",
        "glob ",
    )

    lower = where_sql.lower()

    for token in forbidden:
        if token in lower:
            return None, f"UNSUPPORTED_PARTIAL_INDEX_WHERE:{where_sql}"

    translated = re.sub(
        r"\bIS\s+TRUE\b",
        "IS TRUE",
        where_sql,
        flags=re.I,
    )

    return translated, None


def extract_check_expressions(
    create_sql: str,
) -> list[str]:
    """Extract real CHECK(...) clauses only."""
    results: list[str] = []
    pattern = re.compile(r"\bCHECK\s*\(", re.I)
    cursor = 0

    while True:
        match = pattern.search(create_sql, cursor)
        if match is None:
            break

        open_paren = create_sql.find("(", match.start())
        if open_paren < 0:
            raise RuntimeError("CHECK_OPEN_PAREN_NOT_FOUND")

        index = open_paren + 1
        start = index
        depth = 1
        quote = None

        while index < len(create_sql) and depth > 0:
            char = create_sql[index]

            if quote is not None:
                if char == quote:
                    if (
                        index + 1 < len(create_sql)
                        and create_sql[index + 1] == quote
                    ):
                        index += 2
                        continue
                    quote = None
                index += 1
                continue

            if char in ("'", '"'):
                quote = char
            elif char == "(":
                depth += 1
            elif char == ")":
                depth -= 1

            index += 1

        if depth != 0:
            raise RuntimeError("UNBALANCED_CHECK_CONSTRAINT")

        results.append(create_sql[start:index - 1].strip())
        cursor = index

    return results


def translate_check_expression(
    expression: str,
) -> tuple[str | None, str | None]:
    lower = expression.lower()
    unsupported = (
        "glob",
        "regexp",
        "julianday(",
        "strftime(",
        "datetime(",
        "randomblob(",
        "typeof(",
        "json_",
    )

    for token in unsupported:
        if token in lower:
            return (
                None,
                f"UNSUPPORTED_CHECK_EXPRESSION:{expression}",
            )

    translated = re.sub(
        r"(?<![<>=!])==(?!=)",
        "=",
        expression,
    )

    return translated, None


def build_ddl(
    root: Path,
) -> tuple[str, dict[str, Any]]:
    base = root / "migration" / "vcl05"

    sqlite_manifest = json.loads(
        (base / "sqlite_schema_manifest.json").read_text(
            encoding="utf-8"
        )
    )
    pg_manifest = json.loads(
        (base / "postgres_schema_manifest.json").read_text(
            encoding="utf-8"
        )
    )

    objects = schema_object_map(sqlite_manifest)

    table_lines = []
    unique_index_lines = []
    fk_lines = []
    regular_index_lines = []
    issues = []
    semantic_reviews = []

    table_names = {
        table["name"]
        for table in pg_manifest["tables"]
    }

    source_tables = {
        table["name"]: table
        for table in sqlite_manifest["tables"]
    }

    check_constraints_by_table: dict[str, list[str]] = {}
    generated_column_tables = []
    trigger_objects = [
        item["name"]
        for item in sqlite_manifest["schema_objects"]
        if item["type"] == "trigger"
    ]
    view_objects = [
        item["name"]
        for item in sqlite_manifest["schema_objects"]
        if item["type"] == "view"
    ]

    for source_table in sqlite_manifest["tables"]:
        create_sql = source_table["sqlite_create_sql"] or ""
        upper = create_sql.upper()

        checks = extract_check_expressions(
            create_sql
        )

        if checks:
            check_constraints_by_table[
                source_table["name"]
            ] = checks

        if (
            " GENERATED " in f" {upper} "
            or " AS (" in upper
        ):
            generated_column_tables.append(
                source_table["name"]
            )

    for table in pg_manifest["tables"]:
        name = table["name"]
        column_defs = []

        for column in table["columns"]:
            pg_type = pg_column_type(column)
            pieces = [
                quote_ident(column["name"]),
                pg_type,
            ]

            identity = is_single_integer_pk(
                table,
                column,
            )

            if identity:
                pieces.append(
                    "GENERATED BY DEFAULT AS IDENTITY"
                )

            source = column["source"]

            if source["not_null"]:
                pieces.append("NOT NULL")

            default_sql, default_issue = translate_default(
                source["default_sql"],
                pg_type,
            )

            if default_sql is not None:
                pieces.append(f"DEFAULT {default_sql}")

            if default_issue:
                if default_issue.startswith(
                    "SEMANTIC_REVIEW_"
                ):
                    semantic_reviews.append(
                        {
                            "table": name,
                            "column": column["name"],
                            "issue": default_issue,
                            "source_default": source[
                                "default_sql"
                            ],
                        }
                    )
                else:
                    issues.append(
                        {
                            "table": name,
                            "column": column["name"],
                            "issue": default_issue,
                        }
                    )

            column_defs.append("    " + " ".join(pieces))

        pk_columns = primary_key_columns(table)

        if pk_columns:
            constraint = stable_name(
                "pk",
                name,
            )
            column_defs.append(
                "    CONSTRAINT "
                + quote_ident(constraint)
                + " PRIMARY KEY ("
                + ", ".join(
                    quote_ident(item)
                    for item in pk_columns
                )
                + ")"
            )

        for check_index, expression in enumerate(
            check_constraints_by_table.get(
                name,
                [],
            ),
            1,
        ):
            translated_check, check_issue = (
                translate_check_expression(
                    expression
                )
            )

            if check_issue:
                issues.append(
                    {
                        "table": name,
                        "check_index": check_index,
                        "issue": check_issue,
                    }
                )
                continue

            check_name = stable_name(
                "ck",
                name,
                str(check_index),
            )

            column_defs.append(
                "    CONSTRAINT "
                + quote_ident(check_name)
                + " CHECK ("
                + translated_check
                + ")"
            )

        table_lines.append(
            "CREATE TABLE "
            + quote_ident(name)
            + " (\n"
            + ",\n".join(column_defs)
            + "\n);"
        )

        source_table = source_tables[name]

        for index in source_table["indexes"]:
            if index["origin"] == "pk":
                continue

            columns = index["columns"]

            if not columns:
                issues.append(
                    {
                        "table": name,
                        "index": index["name"],
                        "issue": "INDEX_HAS_NO_SIMPLE_COLUMNS",
                    }
                )
                continue

            original = objects.get(
                ("index", index["name"])
            )

            raw_sql = (
                original["sql"]
                if original is not None
                else None
            )

            where_sql = None
            where_issue = None

            if index["partial"]:
                where_sql, where_issue = (
                    translate_partial_where(
                        partial_index_where(raw_sql)
                    )
                )

                if where_issue:
                    issues.append(
                        {
                            "table": name,
                            "index": index["name"],
                            "issue": where_issue,
                        }
                    )
                    continue

                if where_sql is None:
                    issues.append(
                        {
                            "table": name,
                            "index": index["name"],
                            "issue": "PARTIAL_INDEX_WHERE_NOT_FOUND",
                        }
                    )
                    continue

            if index["name"].startswith(
                "sqlite_autoindex_"
            ):
                pg_index_name = stable_name(
                    "uq" if index["unique"] else "ix",
                    name,
                    *columns,
                )
            else:
                pg_index_name = index["name"]

            statement = (
                "CREATE "
                + ("UNIQUE " if index["unique"] else "")
                + "INDEX "
                + quote_ident(pg_index_name)
                + " ON "
                + quote_ident(name)
                + " ("
                + ", ".join(
                    quote_ident(column_name)
                    for column_name in columns
                )
                + ")"
            )

            if where_sql:
                statement += " WHERE " + where_sql

            statement += ";"

            if index["unique"]:
                unique_index_lines.append(statement)
            else:
                regular_index_lines.append(statement)

        for fk in group_foreign_keys(table):
            if fk["referenced_table"] not in table_names:
                issues.append(
                    {
                        "table": name,
                        "foreign_key": fk["id"],
                        "issue": (
                            "FK_REFERENCES_UNKNOWN_TABLE:"
                            + fk["referenced_table"]
                        ),
                    }
                )
                continue

            constraint_name = stable_name(
                "fk",
                name,
                str(fk["id"]),
                fk["referenced_table"],
            )

            statement = (
                "ALTER TABLE "
                + quote_ident(name)
                + " ADD CONSTRAINT "
                + quote_ident(constraint_name)
                + " FOREIGN KEY ("
                + ", ".join(
                    quote_ident(column)
                    for column in fk["from_columns"]
                )
                + ") REFERENCES "
                + quote_ident(fk["referenced_table"])
            )

            if all(
                column is not None
                for column in fk["to_columns"]
            ):
                statement += (
                    " ("
                    + ", ".join(
                        quote_ident(column)
                        for column in fk["to_columns"]
                    )
                    + ")"
                )

            update_action = normalize_fk_action(
                fk["on_update"]
            )
            delete_action = normalize_fk_action(
                fk["on_delete"]
            )

            if update_action and update_action != "NO ACTION":
                statement += (
                    " ON UPDATE "
                    + update_action
                )

            if delete_action and delete_action != "NO ACTION":
                statement += (
                    " ON DELETE "
                    + delete_action
                )

            statement += ";"
            fk_lines.append(statement)

    if generated_column_tables:
        issues.append(
            {
                "issue": "GENERATED_COLUMN_TRANSLATION_REQUIRED",
                "tables": sorted(generated_column_tables),
            }
        )

    if trigger_objects:
        issues.append(
            {
                "issue": "TRIGGER_MIGRATION_REQUIRED",
                "objects": sorted(trigger_objects),
            }
        )

    if view_objects:
        issues.append(
            {
                "issue": "VIEW_MIGRATION_REQUIRED",
                "objects": sorted(view_objects),
            }
        )

    ddl_sections = [
        "-- " + DDL_VERSION,
        "-- Generated from canonical SQLite manifest.",
        "-- Fresh PostgreSQL target only.",
        "-- No DROP statements are emitted.",
        "BEGIN;",
        "",
        "-- TABLES",
        "\n\n".join(table_lines),
        "",
        "-- UNIQUE INDEXES",
        "\n".join(sorted(unique_index_lines)),
        "",
        "-- FOREIGN KEYS",
        "\n".join(sorted(fk_lines)),
        "",
        "-- NON-UNIQUE INDEXES",
        "\n".join(sorted(regular_index_lines)),
        "",
        "COMMIT;",
        "",
    ]

    ddl = "\n".join(ddl_sections)

    validation = {
        "ddl_version": DDL_VERSION,
        "source_schema_fingerprint": pg_manifest[
            "source_schema_fingerprint"
        ],
        "table_count": len(table_lines),
        "unique_index_count": len(unique_index_lines),
        "foreign_key_constraint_count": len(fk_lines),
        "regular_index_count": len(regular_index_lines),
        "check_constraint_table_count": len(
            check_constraints_by_table
        ),
        "check_constraint_count": sum(
            len(items)
            for items in check_constraints_by_table.values()
        ),
        "generated_column_table_count": len(
            generated_column_tables
        ),
        "trigger_count": len(trigger_objects),
        "view_count": len(view_objects),
        "blocking_issue_count": len(issues),
        "blocking_issues": issues,
        "semantic_review_count": len(
            semantic_reviews
        ),
        "semantic_reviews": semantic_reviews,
        "network_used": False,
        "schema_mutated": False,
        "data_mutated": False,
    }

    validation["ddl_sha256"] = hashlib.sha256(
        ddl.encode("utf-8")
    ).hexdigest()

    return ddl, validation


def write_outputs(root: Path) -> None:
    ddl, validation = build_ddl(root)

    base = root / "migration" / "vcl05"

    (base / "postgres_schema.sql").write_text(
        ddl,
        encoding="utf-8",
        newline="\n",
    )

    (base / "postgres_schema_validation.json").write_text(
        json.dumps(
            validation,
            ensure_ascii=False,
            indent=2,
            sort_keys=True,
        )
        + "\n",
        encoding="utf-8",
        newline="\n",
    )


if __name__ == "__main__":
    write_outputs(Path.cwd())
