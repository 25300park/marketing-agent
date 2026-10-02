import sqlite3

from database_sql import (
    begin_write_transaction,
    foreign_key_check,
    has_unique_index,
    table_columns,
    table_exists,
)


class FakeCursor:
    def __init__(self, rows):
        self._rows = list(rows)

    def fetchone(self):
        return self._rows[0] if self._rows else None

    def fetchall(self):
        return list(self._rows)


class FakePostgresConnection:
    backend = "POSTGRESQL"

    def __init__(self):
        self.calls = []

    def execute(self, sql, parameters=()):
        normalized = " ".join(str(sql).split())
        parameters = tuple(parameters)
        self.calls.append((normalized, parameters))

        if "information_schema.tables" in normalized:
            if parameters == ("present_table",):
                return FakeCursor([("present_table",)])
            return FakeCursor([])

        if "information_schema.columns" in normalized:
            return FakeCursor([
                ("id",),
                ("email",),
            ])

        if "FROM pg_class AS tbl" in normalized:
            return FakeCursor([
                ("users_email_key", "email", 1),
            ])

        if "FROM pg_constraint AS con" in normalized:
            if parameters == ("child", "child"):
                return FakeCursor([
                    ("child_parent_id_fkey",),
                ])
            return FakeCursor([])

        if normalized == "BEGIN":
            return FakeCursor([])

        raise AssertionError(normalized)


def test_sqlite_schema_helpers():
    connection = sqlite3.connect(":memory:")

    try:
        connection.execute("PRAGMA foreign_keys=OFF")

        connection.execute(
            "CREATE TABLE users ("
            "id INTEGER PRIMARY KEY AUTOINCREMENT, "
            "email TEXT NOT NULL UNIQUE"
            ")"
        )

        connection.execute(
            "CREATE TABLE parent ("
            "id INTEGER PRIMARY KEY"
            ")"
        )

        connection.execute(
            "CREATE TABLE child ("
            "id INTEGER PRIMARY KEY, "
            "parent_id INTEGER, "
            "FOREIGN KEY(parent_id) REFERENCES parent(id)"
            ")"
        )

        connection.execute(
            "INSERT INTO child(id, parent_id) VALUES (?, ?)",
            (1, 999),
        )
        connection.commit()

        assert table_exists(connection, "users") is True
        assert table_exists(connection, "missing_table") is False

        assert table_columns(connection, "users") == [
            "id",
            "email",
        ]

        assert has_unique_index(
            connection,
            "users",
            "email",
        ) is True

        assert has_unique_index(
            connection,
            "users",
            "id",
        ) is False

        assert foreign_key_check(
            connection,
            "child",
        )

        backend = begin_write_transaction(connection)
        assert backend == "SQLITE"
        connection.rollback()

    finally:
        connection.close()


def test_postgres_schema_helpers():
    connection = FakePostgresConnection()

    assert table_exists(
        connection,
        "present_table",
    ) is True

    assert table_exists(
        connection,
        "missing_table",
    ) is False

    assert table_columns(
        connection,
        "users",
    ) == [
        "id",
        "email",
    ]

    assert has_unique_index(
        connection,
        "users",
        "email",
    ) is True

    assert has_unique_index(
        connection,
        "users",
        "id",
    ) is False

    issues = foreign_key_check(
        connection,
        "child",
    )

    assert issues == [
        ("child_parent_id_fkey",),
    ]

    backend = begin_write_transaction(connection)
    assert backend == "POSTGRESQL"

    sql = [
        call[0]
        for call in connection.calls
    ]

    assert any(
        "information_schema.tables" in item
        for item in sql
    )

    assert any(
        "information_schema.columns" in item
        for item in sql
    )

    assert any(
        "FROM pg_class AS tbl" in item
        for item in sql
    )

    assert any(
        "FROM pg_constraint AS con" in item
        for item in sql
    )

    assert "BEGIN" in sql


if __name__ == "__main__":
    test_sqlite_schema_helpers()
    test_postgres_schema_helpers()

    print("VCL04C_B10_C1R_SQLITE_SCHEMA_HELPERS_PASS = True")
    print("VCL04C_B10_C1R_POSTGRES_SCHEMA_HELPERS_PASS = True")
    print("VCL04C_B10_C1R_TABLE_EXISTS_PASS = True")
    print("VCL04C_B10_C1R_TABLE_COLUMNS_PASS = True")
    print("VCL04C_B10_C1R_UNIQUE_INDEX_PASS = True")
    print("VCL04C_B10_C1R_FOREIGN_KEY_CHECK_PASS = True")
    print("VCL04C_B10_C1R_WRITE_TRANSACTION_PASS = True")
    print("VCL04C_B10_C1R_FOUNDATION_TEST_PASS = True")
