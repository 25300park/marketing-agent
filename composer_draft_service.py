import hashlib
import json

from channel_content_adapter_service import SUPPORTED_CHANNELS


class ComposerDraftService:
    SCHEMA_VERSION = "OPS003_COMPOSER_SNAPSHOT_V1"

    def __init__(self, store):
        self.store = store

    @staticmethod
    def _canonical_json(value):
        return json.dumps(
            value,
            ensure_ascii=False,
            sort_keys=True,
            separators=(",", ":"),
        )

    @classmethod
    def _sha256_json(cls, value):
        return hashlib.sha256(
            cls._canonical_json(value).encode("utf-8")
        ).hexdigest()

    @staticmethod
    def _sha256_text(value):
        return hashlib.sha256(
            str(value).encode("utf-8")
        ).hexdigest()

    @staticmethod
    def _normalize_master_content(value):
        if not isinstance(value, dict):
            raise ValueError("COMPOSER_MASTER_CONTENT_REQUIRED")

        return {
            "title": str(value.get("title") or "").strip(),
            "body": str(value.get("body") or ""),
            "cta": str(value.get("cta") or "").strip(),
            "url": str(value.get("url") or "").strip(),
            "hashtags": [
                str(item).strip()
                for item in (value.get("hashtags") or [])
                if str(item).strip()
            ],
        }

    @staticmethod
    def _normalize_channels(value):
        if not isinstance(value, dict) or not value:
            raise ValueError("COMPOSER_CHANNELS_REQUIRED")

        normalized = {}

        for channel, payload in value.items():
            name = str(channel or "").strip().upper()

            if name not in SUPPORTED_CHANNELS:
                raise ValueError(
                    f"COMPOSER_CHANNEL_UNSUPPORTED:{name}"
                )

            if not isinstance(payload, dict):
                raise ValueError(
                    f"COMPOSER_CHANNEL_PAYLOAD_INVALID:{name}"
                )

            normalized[name] = json.loads(
                json.dumps(payload, ensure_ascii=False)
            )

        return normalized

    @staticmethod
    def _row_dict(row):
        return dict(row) if row is not None else None

    def save_draft(
        self,
        content_id,
        *,
        base_version,
        master_content,
        channels,
        created_by="COMPOSER_UI",
    ):
        content_id = str(content_id or "").strip()

        if not content_id:
            raise ValueError("CONTENT_ID_REQUIRED")

        base_version = int(base_version or 0)
        if base_version < 1:
            raise ValueError("COMPOSER_BASE_VERSION_REQUIRED")

        master = self._normalize_master_content(master_content)
        channel_payloads = self._normalize_channels(channels)

        with self.store._connect() as conn:
            workflow_row = conn.execute(
                '''
                SELECT *
                FROM marketing_content_workflows
                WHERE content_id = ?
                LIMIT 1
                ''',
                (content_id,),
            ).fetchone()

            if workflow_row is None:
                raise ValueError("CONTENT_WORKFLOW_NOT_FOUND")

            workflow = self._row_dict(workflow_row)
            current_version = int(
                workflow.get("current_version", 0) or 0
            )

            if current_version != base_version:
                raise ValueError(
                    "STALE_CONTENT_BASE_VERSION: "
                    f"base={base_version}, "
                    f"current={current_version}"
                )

            latest_row = conn.execute(
                '''
                SELECT *
                FROM content_objects
                WHERE content_id = ?
                ORDER BY content_version DESC
                LIMIT 1
                ''',
                (content_id,),
            ).fetchone()

            if latest_row is None:
                raise ValueError("CONTENT_VERSION_NOT_FOUND")

            latest = self._row_dict(latest_row)
            latest_version = int(latest["content_version"])

            if latest_version != base_version:
                raise ValueError(
                    "STALE_CONTENT_BASE_VERSION: "
                    f"base={base_version}, "
                    f"latest={latest_version}"
                )

            publisher_job = conn.execute(
                '''
                SELECT job_id, status
                FROM marketing_publisher_jobs
                WHERE content_id = ?
                  AND content_version = ?
                LIMIT 1
                ''',
                (content_id, base_version),
            ).fetchone()

            if publisher_job is not None:
                raise ValueError(
                    "COMPOSER_DRAFT_PUBLISHER_JOB_EXISTS"
                )

            next_version = base_version + 1

            snapshot = {
                "schema_version": self.SCHEMA_VERSION,
                "content_id": content_id,
                "base_version": base_version,
                "saved_version": next_version,
                "master_content": master,
                "channels": channel_payloads,
            }
            snapshot_hash = self._sha256_json(snapshot)

            try:
                existing_metadata = json.loads(
                    workflow.get("metadata_json") or "{}"
                )
            except Exception as exc:
                raise ValueError(
                    "CONTENT_METADATA_INVALID"
                ) from exc

            if not isinstance(existing_metadata, dict):
                raise ValueError("CONTENT_METADATA_INVALID")

            metadata = dict(existing_metadata)
            metadata.update({
                "composer_snapshot": snapshot,
                "composer_snapshot_hash": snapshot_hash,
                "composer_snapshot_schema": self.SCHEMA_VERSION,
            })

            content_body = master["body"]
            content_hash = self._sha256_text(content_body)
            now = self.store._now()

            conn.execute(
                '''
                UPDATE content_objects
                SET status = 'SUPERSEDED'
                WHERE content_id = ?
                  AND content_version < ?
                ''',
                (content_id, next_version),
            )

            conn.execute(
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
                VALUES (?, ?, ?, ?, 'SHA-256', ?, ?, 'CURRENT')
                ''',
                (
                    content_id,
                    next_version,
                    content_body,
                    content_hash,
                    str(created_by or "COMPOSER_UI"),
                    now,
                ),
            )

            conn.execute(
                '''
                UPDATE marketing_content_workflows
                SET workflow_status = 'DRAFT',
                    current_version = ?,
                    metadata_json = ?,
                    updated_at = ?
                WHERE content_id = ?
                ''',
                (
                    next_version,
                    json.dumps(
                        metadata,
                        ensure_ascii=False,
                    ),
                    now,
                    content_id,
                ),
            )

            conn.commit()

        return {
            "content_id": content_id,
            "base_version": base_version,
            "saved_version": next_version,
            "content_hash": content_hash,
            "composer_snapshot_hash": snapshot_hash,
            "workflow_status": "DRAFT",
            "snapshot": snapshot,
            "governance": {
                "qa_created": False,
                "ceo_approval_created": False,
                "publisher_job_created": False,
                "provider_write_requested": False,
                "publisher_execution_requested": False,
            },
        }
