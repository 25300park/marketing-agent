import contextlib
import json
import sqlite3

from composer_draft_service import (
    ComposerDraftService,
)
from qa_production_service import (
    QAProductionService,
)


class FakeStore:
    def __init__(self):
        self.conn = sqlite3.connect(
            ":memory:"
        )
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

        body = (
            "Canonical source body."
        )

        content_hash = (
            ComposerDraftService
            ._sha256_text(
                body
            )
        )

        self.source_hash = (
            content_hash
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
            VALUES (?, 1, ?, ?, 'SHA-256', '06', ?, 'CURRENT')
            ''',
            (
                "CONTENT-OPS004E",
                body,
                content_hash,
                "2026-09-20T00:00:00Z",
            ),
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
            VALUES (?, ?, 'DRAFT', 1, ?, ?)
            ''',
            (
                "CONTENT-OPS004E",
                "CMP-OPS004E",
                '{"existing":"keep"}',
                "2026-09-20T00:00:00Z",
            ),
        )

        self.conn.commit()

    @contextlib.contextmanager
    def _connect(self):
        yield self.conn

    @staticmethod
    def _now():
        return (
            "2026-09-20T01:00:00Z"
        )


store = FakeStore()
service = ComposerDraftService(
    store
)

provenance = {
    "contract_version":
        "OPS004_REPURPOSING_CONTRACT_V1",
    "mode":
        "SUMMARY",
    "repurpose_hash":
        "repurpose-hash-001",
    "source_binding": {
        "content_id":
            "CONTENT-OPS004E",
        "source_content_version":
            1,
        "source_content_hash":
            store.source_hash,
    },
    "loaded_from_preview":
        True,
}

channels = {
    "FACEBOOK": {
        "message":
            "Repurposed FB copy",
    },
}

result = service.save_draft(
    "CONTENT-OPS004E",
    base_version=1,
    master_content={
        "title":
            "Repurposed title",
        "body":
            "Repurposed body",
        "cta":
            "Contact",
        "url":
            "https://rbs-homes.com/",
        "hashtags":
            ["BGC"],
    },
    channels=channels,
    repurposing_provenance=
        provenance,
)

assert (
    result["saved_version"]
    == 2
)

assert (
    result["repurposing"][
        "mode"
    ]
    == "SUMMARY"
)

row = store.conn.execute(
    '''
    SELECT metadata_json
    FROM marketing_content_workflows
    WHERE content_id = ?
    ''',
    (
        "CONTENT-OPS004E",
    ),
).fetchone()

metadata = json.loads(
    row["metadata_json"]
)

assert (
    metadata["existing"]
    == "keep"
)

assert (
    metadata["repurposing"][
        "repurpose_hash"
    ]
    == "repurpose-hash-001"
)

snapshot = metadata[
    "composer_snapshot"
]

assert (
    snapshot[
        "repurposing_provenance"
    ][
        "source_binding"
    ][
        "source_content_version"
    ]
    == 1
)

qa_hash = (
    QAProductionService(
        None
    )
    ._sha256_json(
        snapshot
    )
)

assert (
    metadata[
        "composer_snapshot_hash"
    ]
    == qa_hash
)

tampered = dict(
    snapshot
)
tampered[
    "repurposing_provenance"
] = dict(
    snapshot[
        "repurposing_provenance"
    ]
)
tampered[
    "repurposing_provenance"
][
    "repurpose_hash"
] = "tampered"

assert (
    QAProductionService(
        None
    )
    ._sha256_json(
        tampered
    )
    != qa_hash
)

print(
    "OPS004E_PROVENANCE_METADATA_PASS = True"
)
print(
    "OPS004E_PROVENANCE_IN_COMPOSER_SNAPSHOT_PASS = True"
)
print(
    "OPS004E_PROVENANCE_QA_HASH_BINDING_PASS = True"
)
print(
    "OPS004E_TAMPER_CHANGES_QA_BINDING_PASS = True"
)
print(
    "OPS004E_PROVENANCE_SAVE_TEST = PASS"
)
