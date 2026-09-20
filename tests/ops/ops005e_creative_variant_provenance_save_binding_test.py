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
            """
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
            """
        )

        body = "Canonical source body."
        content_hash = (
            ComposerDraftService
            ._sha256_text(body)
        )
        self.source_hash = content_hash

        self.conn.execute(
            """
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
            """,
            (
                "CONTENT-OPS005E",
                body,
                content_hash,
                "2026-09-21T00:00:00Z",
            ),
        )

        self.conn.execute(
            """
            INSERT INTO marketing_content_workflows (
                content_id,
                campaign_id,
                workflow_status,
                current_version,
                metadata_json,
                updated_at
            )
            VALUES (?, ?, 'DRAFT', 1, ?, ?)
            """,
            (
                "CONTENT-OPS005E",
                "CMP-OPS005E",
                '{"existing":"keep"}',
                "2026-09-21T00:00:00Z",
            ),
        )

        self.conn.commit()

    @contextlib.contextmanager
    def _connect(self):
        yield self.conn

    @staticmethod
    def _now():
        return "2026-09-21T01:00:00Z"


store = FakeStore()
service = ComposerDraftService(store)

variant_provenance = {
    "contract_version":
        "OPS005_CREATIVE_VARIANT_CONTRACT_V1",
    "variant_set_id":
        "cvs-test",
    "variant_set_hash":
        "variant-set-hash",
    "dimension":
        "CTA",
    "experiment_mapping":
        "CTA",
    "selected_variant_id":
        "variant-B",
    "selected_variant_hash":
        "variant-b-hash",
    "selected_label":
        "B",
    "selected_role":
        "TREATMENT",
    "changed_fields":
        ["cta"],
    "source_binding": {
        "content_id":
            "CONTENT-OPS005E",
        "source_content_version":
            1,
        "source_content_hash":
            store.source_hash,
    },
    "loaded_from_preview":
        True,
}

result = service.save_draft(
    "CONTENT-OPS005E",
    base_version=1,
    master_content={
        "title": "Title",
        "body": "Variant body",
        "cta": "Ask MRHOMES",
        "url": "https://rbs-homes.com/",
        "hashtags": ["BGC"],
    },
    channels={
        "FACEBOOK": {
            "message": "copy",
        },
    },
    creative_variant_provenance=
        variant_provenance,
)

assert result["saved_version"] == 2

assert (
    result["creative_variant"][
        "selected_variant_id"
    ]
    == "variant-B"
)

row = store.conn.execute(
    """
    SELECT metadata_json
    FROM marketing_content_workflows
    WHERE content_id = ?
    """,
    ("CONTENT-OPS005E",),
).fetchone()

metadata = json.loads(
    row["metadata_json"]
)

assert metadata["existing"] == "keep"

assert (
    metadata["creative_variant"][
        "variant_set_id"
    ]
    == "cvs-test"
)

snapshot = metadata[
    "composer_snapshot"
]

assert (
    snapshot[
        "creative_variant_provenance"
    ][
        "selected_variant_hash"
    ]
    == "variant-b-hash"
)

qa_hash = QAProductionService(
    None
)._sha256_json(
    snapshot
)

assert (
    metadata[
        "composer_snapshot_hash"
    ]
    == qa_hash
)

tampered = dict(snapshot)
tampered[
    "creative_variant_provenance"
] = dict(
    snapshot[
        "creative_variant_provenance"
    ]
)
tampered[
    "creative_variant_provenance"
][
    "selected_variant_hash"
] = "tampered"

assert (
    QAProductionService(
        None
    )._sha256_json(
        tampered
    )
    != qa_hash
)

print(
    "OPS005E_VARIANT_METADATA_PASS = True"
)
print(
    "OPS005E_VARIANT_IN_COMPOSER_SNAPSHOT_PASS = True"
)
print(
    "OPS005E_VARIANT_QA_HASH_BINDING_PASS = True"
)
print(
    "OPS005E_VARIANT_TAMPER_DETECTION_PASS = True"
)
print(
    "OPS005E_PROVENANCE_SAVE_TEST = PASS"
)
