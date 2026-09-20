# -*- coding: utf-8 -*-
"""
Phase 2-I — Publisher Job Model

Creates an immutable publication job snapshot only after canonical
Phase 2-H CEO authorization. No external channel call occurs here.

The job is bound to:
- exact CEO approval
- exact content version/hash
- exact evidence hash
- exact READY asset snapshot (when requested)
- exact target channel/target reference
- deterministic preview payload/hash

Phase 2-J will schedule/queue these jobs. Phase 3 will add real channel
adapters and external publishing.
"""

from __future__ import annotations

import hashlib
import json
import uuid

from ceo_approval_service import CEOApprovalService


_ALLOWED_CHANNELS = {
    "WORDPRESS",
    "FACEBOOK",
    "INSTAGRAM",
    "TELEGRAM",
    "GENERIC",
}

_ALLOWED_STATUSES = {
    "READY",
    "PREVIEW_READY",
    "CANCELLED",
}


class PublisherJobService:
    def __init__(self, store):
        self.store = store
        self.ceo_service = CEOApprovalService(store)

    @staticmethod
    def _canonical_json(value):
        return json.dumps(
            value,
            ensure_ascii=False,
            sort_keys=True,
            separators=(",", ":"),
            default=str,
        )

    @classmethod
    def _sha256_json(cls, value):
        return hashlib.sha256(
            cls._canonical_json(value).encode("utf-8")
        ).hexdigest()

    @staticmethod
    def _normalize_channel(value):
        channel = str(value or "").strip().upper()
        if channel not in _ALLOWED_CHANNELS:
            raise ValueError("PUBLISHER_CHANNEL_INVALID")
        return channel

    @staticmethod
    def _row(row):
        if row is None:
            return None
        item = dict(row)
        for source, target, fallback in (
            ("approval_snapshot_json", "approval_snapshot", {}),
            ("content_snapshot_json", "content_snapshot", {}),
            ("asset_snapshot_json", "asset_snapshot", []),
            ("preview_payload_json", "preview_payload", {}),
            ("metadata_json", "metadata", {}),
        ):
            raw = item.pop(source, None)
            try:
                item[target] = json.loads(raw) if raw else fallback
            except Exception:
                item[target] = fallback
        item["content_version"] = int(
            item.get("content_version", 0) or 0
        )
        return item

    def _load_approval(self, approval_id):
        approval = self.ceo_service.get_approval(
            approval_id
        )
        if approval is None:
            raise ValueError("CEO_APPROVAL_NOT_FOUND")
        if approval.get("status") != "APPROVED":
            raise ValueError(
                "PUBLISHER_JOB_REQUIRES_APPROVED_CEO"
            )

        authorization = (
            self.ceo_service
            .get_publish_authorization(
                approval["content_id"],
                approval["content_version"],
            )
        )
        if (
            not authorization.get("authorized")
            or authorization.get("approval", {}).get(
                "approval_id"
            )
            != approval["approval_id"]
        ):
            raise ValueError(
                "PUBLISHER_JOB_AUTHORIZATION_INVALID"
            )

        return approval

    def _asset_snapshot(
        self,
        content_id,
        content_version,
        asset_ids,
    ):
        if asset_ids is None:
            asset_ids = []

        if not isinstance(asset_ids, list):
            raise ValueError(
                "PUBLISHER_ASSET_IDS_MUST_BE_LIST"
            )

        snapshot = []
        seen = set()

        for raw_id in asset_ids:
            asset_id = str(raw_id or "").strip()
            if not asset_id:
                raise ValueError(
                    "PUBLISHER_ASSET_ID_REQUIRED"
                )
            if asset_id in seen:
                continue
            seen.add(asset_id)

            asset = self.store.get_marketing_asset(
                asset_id
            )
            if asset is None:
                raise ValueError("ASSET_NOT_FOUND")

            if (
                str(asset.get("content_id"))
                != str(content_id)
                or int(
                    asset.get(
                        "source_content_version",
                        0,
                    )
                    or 0
                )
                != int(content_version)
            ):
                raise ValueError(
                    "PUBLISHER_ASSET_CONTENT_MISMATCH"
                )

            if asset.get("status") != "READY":
                raise ValueError(
                    "PUBLISHER_ASSET_NOT_READY"
                )

            snapshot.append({
                "asset_id": asset["asset_id"],
                "asset_type": asset.get(
                    "asset_type",
                    "",
                ),
                "asset_role": asset.get(
                    "asset_role",
                    "",
                ),
                "version": int(
                    asset.get("version", 0) or 0
                ),
                "source_content_version": int(
                    asset.get(
                        "source_content_version",
                        0,
                    )
                    or 0
                ),
                "provider": asset.get(
                    "provider",
                    "",
                ),
                "storage_uri": asset.get(
                    "storage_uri",
                    "",
                ),
                "public_url": asset.get(
                    "public_url",
                    "",
                ),
                "checksum": asset.get(
                    "checksum",
                    "",
                ),
                "mime_type": asset.get(
                    "mime_type",
                    "",
                ),
                "status": asset.get(
                    "status",
                    "",
                ),
            })

        return snapshot

    @staticmethod
    def _content_title(workflow, content):
        title = str(
            workflow.get("title", "")
        ).strip()
        if title:
            return title
        body = str(
            content.get("content_body", "")
        ).strip()
        return body[:80]

    def _preview_payload_base(
        self,
        channel,
        target_ref,
        workflow,
        content,
        assets,
    ):
        body = str(
            content.get("content_body", "")
        )
        asset_ids = [
            item["asset_id"]
            for item in assets
        ]

        if channel == "WORDPRESS":
            return {
                "adapter": "WORDPRESS",
                "target_ref": target_ref,
                "method": "POST",
                "resource": "/wp/v2/posts",
                "body": {
                    "title": self._content_title(
                        workflow,
                        content,
                    ),
                    "content": body,
                    "status": "draft",
                },
                "asset_ids": asset_ids,
                "execute": False,
            }

        if channel == "FACEBOOK":
            return {
                "adapter": "META_FACEBOOK",
                "target_ref": target_ref,
                "method": "POST",
                "resource": "/{page-id}/feed",
                "body": {
                    "message": body,
                    "published": False,
                },
                "asset_ids": asset_ids,
                "execute": False,
            }

        if channel == "INSTAGRAM":
            return {
                "adapter": "META_INSTAGRAM",
                "target_ref": target_ref,
                "method": "POST",
                "resource": "/{ig-user-id}/media",
                "body": {
                    "caption": body,
                    "asset_ids": asset_ids,
                    "published": False,
                },
                "asset_ids": asset_ids,
                "execute": False,
            }

        if channel == "TELEGRAM":
            return {
                "adapter": "TELEGRAM",
                "target_ref": target_ref,
                "method": "POST",
                "resource": "/sendMessage",
                "body": {
                    "text": body,
                    "disable_notification": True,
                },
                "asset_ids": asset_ids,
                "execute": False,
            }

        return {
            "adapter": "GENERIC",
            "target_ref": target_ref,
            "body": {
                "content": body,
            },
            "asset_ids": asset_ids,
            "execute": False,
        }


    @staticmethod
    def _composer_channel_payload(
        workflow,
        channel,
    ):
        metadata = workflow.get("metadata") or {}

        if not isinstance(metadata, dict):
            return None

        snapshot = metadata.get("composer_snapshot")

        if not isinstance(snapshot, dict):
            return None

        channels = snapshot.get("channels")

        if not isinstance(channels, dict):
            return None

        payload = channels.get(
            str(channel or "").strip().upper()
        )

        if not isinstance(payload, dict):
            return None

        return {
            str(key): value
            for key, value in payload.items()
        }

    def _preview_payload(
        self,
        channel,
        target_ref,
        workflow,
        content,
        assets,
    ):
        preview = self._preview_payload_base(
            channel,
            target_ref,
            workflow,
            content,
            assets,
        )

        if not isinstance(preview, dict):
            return preview

        composer_payload = self._composer_channel_payload(
            workflow,
            channel,
        )

        if not composer_payload:
            return preview

        merged = dict(preview)
        merged.update(composer_payload)

        metadata = workflow.get("metadata") or {}

        if isinstance(metadata, dict):
            snapshot_hash = str(
                metadata.get("composer_snapshot_hash")
                or ""
            ).strip()

            if snapshot_hash:
                merged["composer_snapshot_hash"] = snapshot_hash

        merged["composer_snapshot_bound"] = True

        return merged

    def create_job(self, approval_id, payload=None):
        payload = dict(payload or {})
        approval = self._load_approval(
            approval_id
        )
        channel = self._normalize_channel(
            payload.get("channel")
        )
        target_ref = str(
            payload.get("target_ref", "")
        ).strip()

        workflow = self.store.get_content_workflow(
            approval["content_id"]
        )
        if workflow is None:
            raise ValueError(
                "CONTENT_WORKFLOW_NOT_FOUND"
            )

        content = self.store.get_content_object(
            approval["content_id"],
            approval["content_version"],
        )
        if content is None:
            raise ValueError(
                "CONTENT_VERSION_NOT_FOUND"
            )

        if (
            str(content.get("content_hash", ""))
            != str(approval["content_hash"])
        ):
            raise ValueError(
                "PUBLISHER_CONTENT_HASH_CHANGED"
            )

        assets = self._asset_snapshot(
            approval["content_id"],
            approval["content_version"],
            payload.get("asset_ids", []),
        )

        if (
            channel == "INSTAGRAM"
            and bool(payload.get("require_asset", True))
            and not assets
        ):
            raise ValueError(
                "PUBLISHER_INSTAGRAM_ASSET_REQUIRED"
            )

        preview = self._preview_payload(
            channel,
            target_ref,
            workflow,
            content,
            assets,
        )
        preview_hash = self._sha256_json(
            preview
        )

        job_id = str(
            payload.get("job_id")
            or f"PUB-{uuid.uuid4().hex}"
        ).strip()
        if not job_id:
            raise ValueError(
                "PUBLISHER_JOB_ID_REQUIRED"
            )

        approval_snapshot = {
            "approval_id": approval["approval_id"],
            "review_id": approval["review_id"],
            "status": approval["status"],
            "content_id": approval["content_id"],
            "content_version": int(
                approval["content_version"]
            ),
            "content_hash": approval["content_hash"],
            "evidence_hash": approval["evidence_hash"],
            "qa_decision_hash":
                approval["qa_decision_hash"],
            "actor": approval.get("actor", ""),
            "decided_at": approval.get(
                "decided_at"
            ),
        }
        content_snapshot = {
            "content_id": content["content_id"],
            "content_version": int(
                content["content_version"]
            ),
            "content_hash": content["content_hash"],
            "content_body": content["content_body"],
            "title": workflow.get("title", ""),
            "content_type": workflow.get(
                "content_type",
                "",
            ),
            "source_channel": workflow.get(
                "channel",
                "",
            ),
        }

        now = self.store._now()

        with self.store._connect() as conn:
            existing = conn.execute(
                """
                SELECT *
                FROM marketing_publisher_jobs
                WHERE approval_id = ?
                  AND channel = ?
                  AND target_ref = ?
                LIMIT 1
                """,
                (
                    str(approval_id),
                    channel,
                    target_ref,
                ),
            ).fetchone()

            if existing is not None:
                item = self._row(existing)
                if (
                    item["content_hash"]
                    != approval["content_hash"]
                    or item["evidence_hash"]
                    != approval["evidence_hash"]
                    or item["preview_payload_hash"]
                    != preview_hash
                ):
                    raise ValueError(
                        "PUBLISHER_JOB_SNAPSHOT_CONFLICT"
                    )
                item["idempotent"] = True
                return item

            by_id = conn.execute(
                """
                SELECT job_id
                FROM marketing_publisher_jobs
                WHERE job_id = ?
                LIMIT 1
                """,
                (job_id,),
            ).fetchone()
            if by_id is not None:
                raise ValueError(
                    "PUBLISHER_JOB_ID_ALREADY_EXISTS"
                )

            conn.execute(
                """
                INSERT INTO marketing_publisher_jobs (
                    job_id,
                    approval_id,
                    content_id,
                    campaign_id,
                    content_version,
                    content_hash,
                    evidence_hash,
                    channel,
                    target_ref,
                    status,
                    publisher_agent_id,
                    approval_snapshot_json,
                    content_snapshot_json,
                    asset_snapshot_json,
                    preview_payload_json,
                    preview_payload_hash,
                    metadata_json,
                    created_at,
                    updated_at,
                    preview_ready_at,
                    cancelled_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'READY', '10',
                        ?, ?, ?, ?, ?, ?, ?, ?, NULL, NULL)
                """,
                (
                    job_id,
                    approval["approval_id"],
                    approval["content_id"],
                    workflow["campaign_id"],
                    int(approval["content_version"]),
                    approval["content_hash"],
                    approval["evidence_hash"],
                    channel,
                    target_ref,
                    self._canonical_json(
                        approval_snapshot
                    ),
                    self._canonical_json(
                        content_snapshot
                    ),
                    self._canonical_json(
                        assets
                    ),
                    self._canonical_json(
                        preview
                    ),
                    preview_hash,
                    self._canonical_json(
                        payload.get(
                            "metadata",
                            {},
                        )
                    ),
                    now,
                    now,
                ),
            )
            conn.commit()

        item = self.get_job(job_id)
        item["idempotent"] = False
        return item

    def get_job(self, job_id):
        with self.store._connect() as conn:
            row = conn.execute(
                """
                SELECT *
                FROM marketing_publisher_jobs
                WHERE job_id = ?
                LIMIT 1
                """,
                (str(job_id),),
            ).fetchone()
        return self._row(row)

    def list_jobs(
        self,
        content_id=None,
        status=None,
        channel=None,
        limit=100,
    ):
        clauses = []
        params = []

        if content_id is not None:
            clauses.append("content_id = ?")
            params.append(str(content_id))

        if status is not None:
            status = str(status).strip().upper()
            if status not in _ALLOWED_STATUSES:
                raise ValueError(
                    "PUBLISHER_JOB_STATUS_INVALID"
                )
            clauses.append("status = ?")
            params.append(status)

        if channel is not None:
            channel = self._normalize_channel(
                channel
            )
            clauses.append("channel = ?")
            params.append(channel)

        where_sql = (
            " WHERE " + " AND ".join(clauses)
            if clauses
            else ""
        )

        with self.store._connect() as conn:
            rows = conn.execute(
                f"""
                SELECT *
                FROM marketing_publisher_jobs
                {where_sql}
                ORDER BY created_at ASC, job_id ASC
                LIMIT ?
                """,
                (
                    *params,
                    max(
                        1,
                        min(int(limit), 1000),
                    ),
                ),
            ).fetchall()

        return [
            self._row(row)
            for row in rows
        ]

    def validate_job(self, job_id):
        job = self.get_job(job_id)
        if job is None:
            raise ValueError(
                "PUBLISHER_JOB_NOT_FOUND"
            )
        if job["status"] == "CANCELLED":
            return {
                "valid": False,
                "reason": "PUBLISHER_JOB_CANCELLED",
                "job": job,
            }

        try:
            approval = self._load_approval(
                job["approval_id"]
            )
        except ValueError as exc:
            return {
                "valid": False,
                "reason": str(exc),
                "job": job,
            }

        if (
            approval["content_hash"]
            != job["content_hash"]
            or approval["evidence_hash"]
            != job["evidence_hash"]
        ):
            return {
                "valid": False,
                "reason":
                    "PUBLISHER_APPROVAL_SNAPSHOT_CHANGED",
                "job": job,
            }

        current = self.store.get_content_object(
            job["content_id"],
            job["content_version"],
        )
        if (
            current is None
            or current.get("content_hash")
            != job["content_hash"]
        ):
            return {
                "valid": False,
                "reason": "PUBLISHER_CONTENT_CHANGED",
                "job": job,
            }

        for snapshot in job["asset_snapshot"]:
            current_asset = (
                self.store.get_marketing_asset(
                    snapshot["asset_id"]
                )
            )
            if current_asset is None:
                return {
                    "valid": False,
                    "reason": "PUBLISHER_ASSET_MISSING",
                    "job": job,
                }
            if current_asset.get("status") != "READY":
                return {
                    "valid": False,
                    "reason": "PUBLISHER_ASSET_NOT_READY",
                    "job": job,
                }
            for key in (
                "checksum",
                "public_url",
                "storage_uri",
                "version",
            ):
                if str(
                    current_asset.get(key, "")
                ) != str(
                    snapshot.get(key, "")
                ):
                    return {
                        "valid": False,
                        "reason":
                            "PUBLISHER_ASSET_SNAPSHOT_CHANGED",
                        "job": job,
                    }

        if (
            self._sha256_json(
                job["preview_payload"]
            )
            != job["preview_payload_hash"]
        ):
            return {
                "valid": False,
                "reason":
                    "PUBLISHER_PAYLOAD_HASH_MISMATCH",
                "job": job,
            }

        return {
            "valid": True,
            "reason": "PUBLISHER_JOB_VALID",
            "job": job,
        }

    def mark_preview_ready(self, job_id):
        validation = self.validate_job(
            job_id
        )
        if not validation["valid"]:
            raise ValueError(
                validation["reason"]
            )

        job = validation["job"]
        if job["status"] == "PREVIEW_READY":
            return job
        if job["status"] != "READY":
            raise ValueError(
                "PUBLISHER_PREVIEW_STATUS_INVALID"
            )

        now = self.store._now()
        with self.store._connect() as conn:
            conn.execute(
                """
                UPDATE marketing_publisher_jobs
                SET status = 'PREVIEW_READY',
                    updated_at = ?,
                    preview_ready_at = ?
                WHERE job_id = ?
                  AND status = 'READY'
                """,
                (
                    now,
                    now,
                    str(job_id),
                ),
            )
            conn.commit()

        return self.get_job(job_id)

    def cancel_job(
        self,
        job_id,
        reason="",
    ):
        job = self.get_job(job_id)
        if job is None:
            raise ValueError(
                "PUBLISHER_JOB_NOT_FOUND"
            )
        if job["status"] == "CANCELLED":
            return job

        now = self.store._now()
        metadata = dict(
            job.get("metadata", {})
        )
        metadata["cancel_reason"] = str(
            reason
        )

        with self.store._connect() as conn:
            conn.execute(
                """
                UPDATE marketing_publisher_jobs
                SET status = 'CANCELLED',
                    metadata_json = ?,
                    updated_at = ?,
                    cancelled_at = ?
                WHERE job_id = ?
                """,
                (
                    self._canonical_json(
                        metadata
                    ),
                    now,
                    now,
                    str(job_id),
                ),
            )
            conn.commit()

        return self.get_job(job_id)
