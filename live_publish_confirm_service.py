# -*- coding: utf-8 -*-
"""CEO-only, one-time LIVE publish confirmation service."""
from datetime import datetime, timezone, timedelta
import uuid
from publisher_job_service import PublisherJobService
from publish_queue_service import PublishQueueService
from src.foundations.publishing_contracts import sha256_json
from workflow_audit_recovery_service import WorkflowAuditRecoveryService


class LivePublishConfirmService:
    def __init__(self, store, ttl_seconds=600, audit_service=None):
        self.store = store
        self.ttl_seconds = int(ttl_seconds)
        self.jobs = PublisherJobService(store)
        self.queue = PublishQueueService(store)
        self.audit = audit_service or WorkflowAuditRecoveryService(store)

    @staticmethod
    def _dt(value=None):
        if value is None:
            return datetime.now(timezone.utc)
        if isinstance(value, datetime):
            dt = value
        else:
            dt = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(timezone.utc)

    @staticmethod
    def _row(row):
        return dict(row) if row is not None else None

    def get(self, confirm_id):
        with self.store._connect() as conn:
            row = conn.execute("SELECT * FROM marketing_live_publish_confirms WHERE confirm_id=? LIMIT 1", (str(confirm_id),)).fetchone()
        return self._row(row)

    def create(self, *, queue_id, approved_by, now=None, ttl_seconds=None):
        if str(approved_by or "").strip().upper() != "CEO":
            raise ValueError("LIVE_CONFIRM_CEO_REQUIRED")
        item = self.queue.get(queue_id)
        if item is None:
            raise ValueError("PUBLISH_QUEUE_NOT_FOUND")
        # UNKNOWN delivery must be reconciled before any new confirm.
        with self.store._connect() as conn:
            state = conn.execute("SELECT current_state FROM marketing_publish_states WHERE queue_id=? LIMIT 1", (str(queue_id),)).fetchone()
        if state is not None and str(state[0]).upper() == "UNKNOWN_DELIVERY":
            raise ValueError("LIVE_CONFIRM_UNKNOWN_DELIVERY_BLOCKED")
        job = self.jobs.get_job(item["job_id"])
        if job is None:
            raise ValueError("PUBLISHER_JOB_NOT_FOUND")
        approved_at = self._dt(now)
        ttl = int(self.ttl_seconds if ttl_seconds is None else ttl_seconds)
        if ttl < 1:
            raise ValueError("LIVE_CONFIRM_TTL_INVALID")
        expires_at = approved_at + timedelta(seconds=ttl)
        attempt_ordinal = int(item.get("attempt_count", 0) or 0) + 1
        asset_hash = sha256_json(job.get("asset_snapshot", []))
        payload = {
            "queue_id": str(queue_id), "job_id": job["job_id"], "attempt_ordinal": attempt_ordinal,
            "channel": job["channel"], "target_ref": job.get("target_ref", ""),
            "content_hash": job["content_hash"], "asset_snapshot_hash": asset_hash,
            "approved_by": "CEO", "approved_at": approved_at.isoformat(timespec="seconds"),
            "expires_at": expires_at.isoformat(timespec="seconds"),
        }
        evidence_hash = sha256_json(payload)
        confirm_id = "LIVE-CONFIRM-" + uuid.uuid4().hex
        created_at = approved_at.isoformat(timespec="seconds")
        with self.store._connect() as conn:
            conn.execute("""INSERT INTO marketing_live_publish_confirms
                (confirm_id,queue_id,job_id,attempt_ordinal,channel,target_ref,content_hash,asset_snapshot_hash,approved_by,approved_at,expires_at,status,consumed_at,evidence_hash,created_at)
                VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                (confirm_id,payload["queue_id"],payload["job_id"],attempt_ordinal,payload["channel"],payload["target_ref"],payload["content_hash"],asset_hash,"CEO",payload["approved_at"],payload["expires_at"],"ACTIVE",None,evidence_hash,created_at))
            conn.commit()
        self.audit.record_audit(entity_type="LIVE_CONFIRM", entity_id=confirm_id, event_type="LIVE_CONFIRM_CREATED", actor="CEO", snapshot={"queue_id": str(queue_id), "job_id": job["job_id"], "attempt_ordinal": attempt_ordinal, "evidence_hash": evidence_hash})
        return self.get(confirm_id)

    def validate_for_claim(self, confirm_id, *, queue_id, attempt_ordinal, now=None, job=None):
        row = self.get(confirm_id)
        if row is None:
            raise ValueError("LIVE_CONFIRM_NOT_FOUND")
        if row["status"] != "ACTIVE":
            raise ValueError("LIVE_CONFIRM_NOT_ACTIVE")
        now_dt = self._dt(now)
        if now_dt >= self._dt(row["expires_at"]):
            with self.store._connect() as conn:
                conn.execute("UPDATE marketing_live_publish_confirms SET status='EXPIRED' WHERE confirm_id=? AND status='ACTIVE'", (str(confirm_id),))
                conn.commit()
            self.audit.record_audit(entity_type="LIVE_CONFIRM", entity_id=str(confirm_id), event_type="LIVE_CONFIRM_EXPIRED", actor="SYSTEM", snapshot={"queue_id": row["queue_id"]})
            raise ValueError("LIVE_CONFIRM_EXPIRED")
        if str(row["queue_id"]) != str(queue_id):
            raise ValueError("LIVE_CONFIRM_QUEUE_MISMATCH")
        if int(row["attempt_ordinal"]) != int(attempt_ordinal):
            raise ValueError("LIVE_CONFIRM_ATTEMPT_MISMATCH")
        current_job = job or self.jobs.get_job(row["job_id"])
        if current_job is None:
            raise ValueError("PUBLISHER_JOB_NOT_FOUND")
        checks = [
            (str(row["job_id"]) == str(current_job["job_id"]), "LIVE_CONFIRM_JOB_MISMATCH"),
            (str(row["channel"]) == str(current_job["channel"]), "LIVE_CONFIRM_CHANNEL_MISMATCH"),
            (str(row["target_ref"]) == str(current_job.get("target_ref", "")), "LIVE_CONFIRM_TARGET_MISMATCH"),
            (str(row["content_hash"]) == str(current_job["content_hash"]), "LIVE_CONFIRM_CONTENT_MISMATCH"),
            (str(row["asset_snapshot_hash"]) == sha256_json(current_job.get("asset_snapshot", [])), "LIVE_CONFIRM_ASSET_MISMATCH"),
        ]
        for ok, code in checks:
            if not ok:
                raise ValueError(code)
        return row

    def consume(self, confirm_id, *, now=None):
        now_iso = self._dt(now).isoformat(timespec="seconds")
        with self.store._connect() as conn:
            cursor = conn.execute("""UPDATE marketing_live_publish_confirms SET status='CONSUMED', consumed_at=?
                WHERE confirm_id=? AND status='ACTIVE' AND expires_at>?""", (now_iso, str(confirm_id), now_iso))
            if cursor.rowcount != 1:
                conn.rollback()
                row = self.get(confirm_id)
                if row is None:
                    raise ValueError("LIVE_CONFIRM_NOT_FOUND")
                if row["status"] != "ACTIVE":
                    raise ValueError("LIVE_CONFIRM_NOT_ACTIVE")
                raise ValueError("LIVE_CONFIRM_EXPIRED")
            conn.commit()
        row = self.get(confirm_id)
        self.audit.record_audit(entity_type="LIVE_CONFIRM", entity_id=str(confirm_id), event_type="LIVE_CONFIRM_CONSUMED", actor="SYSTEM", snapshot={"queue_id": row["queue_id"], "attempt_ordinal": row["attempt_ordinal"], "evidence_hash": row["evidence_hash"]})
        return row
