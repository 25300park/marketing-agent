from database_sql import PortableCursor, PortableRow


class Description:
    def __init__(self, name):
        self.name = name


class RowCursor:
    description = (
        Description("id"),
        Description("payload"),
    )

    def fetchone(self):
        return ("row-1", "payload-1")

    def fetchall(self):
        return [
            ("row-1", "payload-1"),
            ("row-2", "payload-2"),
        ]

    def fetchmany(self, size=None):
        return self.fetchall()[: size or 1]

    def __iter__(self):
        return iter(self.fetchall())


cursor = PortableCursor(
    RowCursor()
)

row = cursor.fetchone()

assert isinstance(row, PortableRow)
assert row[0] == "row-1"
assert row["id"] == "row-1"
assert row[1] == "payload-1"
assert row["payload"] == "payload-1"
assert dict(row)["payload"] == "payload-1"

rows = cursor.fetchall()

assert rows[1][0] == "row-2"
assert rows[1]["payload"] == "payload-2"

print("VCL04C_B2_PORTABLE_ROW_INDEX_ACCESS_PASS = True")
print("VCL04C_B2_PORTABLE_ROW_KEY_ACCESS_PASS = True")
print("VCL04C_B2_PORTABLE_ROW_DICT_COMPAT_PASS = True")
print("VCL04C_B2_SELECTED_STORE_MIGRATION_TEST = PASS")
