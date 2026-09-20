import sqlite3
import tempfile
from pathlib import Path

from live_outcome_store import (
    LiveOutcomeStore,
)


with tempfile.TemporaryDirectory() as td:
    db = Path(td) / "schema.db"

    LiveOutcomeStore(
        db
    )

    conn = sqlite3.connect(
        db
    )

    columns = {
        row[1]
        for row
        in conn.execute(
            "PRAGMA table_info(live_outcome_snapshots)"
        ).fetchall()
    }

    conn.close()

required_existing = {
    "id",
    "fingerprint",
    "provider",
    "provider_object_id",
    "campaign_id",
    "content_id",
    "execution_id",
    "receipt_id",
    "lineage_type",
    "observed_at",
    "freshness",
    "quality",
    "payload",
    "created_at",
}

assert required_existing <= columns

assert (
    "content_version"
    not in columns
)

assert (
    "metrics"
    not in columns
)

assert (
    "raw_provider_payload"
    not in columns
)

print(
    "OPS006C_SCHEMA_UNCHANGED_PASS = True"
)
print(
    "OPS006C_JSON_PAYLOAD_EXTENSION_PASS = True"
)
print(
    "OPS006C_NO_NEW_COLUMN_REQUIRED_PASS = True"
)
print(
    "OPS006C_SCHEMA_COMPATIBILITY_TEST = PASS"
)
