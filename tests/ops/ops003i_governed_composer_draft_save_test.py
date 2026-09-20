import contextlib
import json
import sqlite3

from composer_draft_service import ComposerDraftService
from qa_production_service import QAProductionService


class FakeStore:
    def __init__(self):
        self.conn = sqlite3.connect(":memory:")
        self.conn.row_factory = sqlite3.Row

        self.conn.executescript(
            '''
            CREATE TABLE content_objects (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                content_id TEXT NOT NULL,
                content_version INTEGER NOT NULL,
                content_body TEXT NOT NULL,
                content_hash TEXT NOT NULL,
                hash_algorithm TEXT NOT NULL,
                created_by TEXT NOT NULL,
                created_at TEXT NOT NULL,
                status TEXT NOT NULL
            );

            CREATE TABLE marketing_content_workflows (
                content_id TEXT PRIMARY KEY,
                campaign_id TEXT NOT NULL,
                workflow_status TEXT NOT NULL,
                current_version INTEGER NOT NULL,
                metadata_json TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );

            CREATE TABLE marketing_publisher_jobs (
                job_id TEXT PRIMARY KEY,
                content_id TEXT NOT NULL,
                content_version INTEGER NOT NULL,
                status TEXT NOT NULL
            );
            '''
        )

        self.conn.execute(
            '''
            INSERT INTO content_objects (
                content_id,
                content_version,
                content_body,
                content_hash,
                hash_algorithm,
                created_by,
                created_at,
                status
            )
            VALUES (
                'CONTENT-OPS003I',
                1,
                'Base canonical copy',
                'basehash',
                'SHA-256',
                '06',
                '2026-09-20T00:00:00Z',
                'CURRENT'
            )
            '''
        )

        self.conn.execute(
            '''
            INSERT INTO marketing_content_workflows (
                content_id,
                campaign_id,
                workflow_status,
                current_version,
                metadata_json,
                updated_at
            )
            VALUES (
                'CONTENT-OPS003I',
                'CMP-OPS003I',
                'REVIEW_READY',
                1,
                '{"existing":"keep"}',
                '2026-09-20T00:00:00Z'
            )
            '''
        )
        self.conn.commit()

    @contextlib.contextmanager
    def _connect(self):
        yield self.conn

    @staticmethod
    def _now():
        return "2026-09-20T01:00:00Z"


store = FakeStore()
service = ComposerDraftService(store)

channels = {
    "FACEBOOK": {"message": "Facebook governed copy"},
    "INSTAGRAM": {"caption": "Instagram governed copy"},
    "TIKTOK": {"caption": "TikTok governed copy"},
    "YOUTUBE": {
        "title": "YouTube title",
        "description": "YouTube governed copy",
    },
    "THREADS": {"text": "Threads governed copy"},
    "X": {"text": "X governed copy"},
}

result = service.save_draft(
    "CONTENT-OPS003I",
    base_version=1,
    master_content={
        "title": "Governed Composer Draft",
        "body": "New canonical master copy",
        "cta": "Message MRHOMES",
        "url": "https://rbs-homes.com/",
        "hashtags": ["BGC", "MRHOMES"],
    },
    channels=channels,
)

assert result["saved_version"] == 2
assert result["workflow_status"] == "DRAFT"
assert result["governance"] == {
    "qa_created": False,
    "ceo_approval_created": False,
    "publisher_job_created": False,
    "provider_write_requested": False,
    "publisher_execution_requested": False,
}

rows = store.conn.execute(
    '''
    SELECT content_version, content_body, status
    FROM content_objects
    WHERE content_id = 'CONTENT-OPS003I'
    ORDER BY content_version
    '''
).fetchall()

assert len(rows) == 2
assert rows[0]["status"] == "SUPERSEDED"
assert rows[1]["content_version"] == 2
assert rows[1]["content_body"] == "New canonical master copy"
assert rows[1]["status"] == "CURRENT"

workflow = dict(
    store.conn.execute(
        '''
        SELECT *
        FROM marketing_content_workflows
        WHERE content_id = 'CONTENT-OPS003I'
        '''
    ).fetchone()
)

assert workflow["current_version"] == 2
assert workflow["workflow_status"] == "DRAFT"

metadata = json.loads(workflow["metadata_json"])
assert metadata["existing"] == "keep"
assert metadata["composer_snapshot"]["channels"] == channels

qa_hash = QAProductionService(None)._sha256_json(
    metadata["composer_snapshot"]
)
assert metadata["composer_snapshot_hash"] == qa_hash

try:
    service.save_draft(
        "CONTENT-OPS003I",
        base_version=1,
        master_content={"body": "stale"},
        channels=channels,
    )
except ValueError as exc:
    assert str(exc).startswith(
        "STALE_CONTENT_BASE_VERSION"
    )
else:
    raise AssertionError(
        "STALE_BASE_VERSION_NOT_BLOCKED"
    )

store.conn.execute(
    '''
    INSERT INTO marketing_publisher_jobs (
        job_id,
        content_id,
        content_version,
        status
    )
    VALUES (
        'PUB-OPS003I',
        'CONTENT-OPS003I',
        2,
        'READY'
    )
    '''
)
store.conn.commit()

try:
    service.save_draft(
        "CONTENT-OPS003I",
        base_version=2,
        master_content={
            "body": "blocked after publisher job"
        },
        channels=channels,
    )
except ValueError as exc:
    assert (
        str(exc)
        == "COMPOSER_DRAFT_PUBLISHER_JOB_EXISTS"
    )
else:
    raise AssertionError(
        "PUBLISHER_JOB_GUARD_NOT_ENFORCED"
    )

print("OPS003I_ATOMIC_VERSION_SAVE_PASS = True")
print("OPS003I_OLD_VERSION_SUPERSEDED_PASS = True")
print("OPS003I_WORKFLOW_VERSION_SYNC_PASS = True")
print("OPS003I_METADATA_MERGE_PASS = True")
print("OPS003I_COMPOSER_HASH_QA_COMPAT_PASS = True")
print("OPS003I_STALE_BASE_BLOCK_PASS = True")
print("OPS003I_PUBLISHER_JOB_GUARD_PASS = True")
print("OPS003I_AUTO_QA = False")
print("OPS003I_AUTO_CEO = False")
print("OPS003I_AUTO_PUBLISHER_JOB = False")
print("OPS003I_PROVIDER_WRITE = False")
print("OPS003I_DRAFT_SAVE_TEST = PASS")
