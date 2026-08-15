# -*- coding: utf-8 -*-
"""
Phase 2-L — Audit / Recovery

Read/write operational safety layer for the Phase 2 production workflow.

Responsibilities:
- immutable workflow audit events
- deterministic integrity scans
- expired queue claim recovery
- safe FAILED queue retry recovery when authority/snapshots remain valid
- recovery action history
- fail-closed behavior when approval/content/asset validation is invalid

No external publishing occurs here.
"""

from __future__ import annotations

from datetime import datetime, timezone
import json
import uuid

from campaign_dashboard_service import CampaignDashboardService
from publisher_job_service import PublisherJobService
from publish_queue_service import PublishQueueService


_SEVERITIES = {"INFO", "WARN", "ERROR", "CRITICAL"}
_RECOVERY_STATUSES = {"PENDING", "COMPLETED", "BLOCKED", "FAILED"}


class WorkflowAuditRecoveryService:
    def __init__(self, store):
        self.store = store
        self.dashboard = CampaignDashboardService(store)
        self.publisher = PublisherJobService(store)
        self.queue = PublishQueueService(store)

    @staticmethod
    def _canonical_json(value):
        return json.dumps(
            value,
            ensure_ascii=False,
            sort_keys=True,
            separators=(",", ":"),
            default=str,
        )

    @staticmethod
    def _decode_json(value, fallback):
        try:
            return json.loads(value or "")
        except Exception:
            return fallback

    @staticmethod
    def _now():
        return datetime.now(timezone.utc).isoformat(
            timespec="seconds"
        )

    @classmethod
    def _audit_row(cls, row):
        if row is None:
            return None
        item = dict(row)
        item["snapshot"] = cls._decode_json(
            item.pop("snapshot_json", "{}"),
            {},
        )
        return item

    @classmethod
    def _recovery_row(cls, row):
        if row is None:
            return None
        item = dict(row)
        item["before_snapshot"] = cls._decode_json(
            item.pop("before_snapshot_json", "{}"),
            {},
        )
        item["after_snapshot"] = cls._decode_json(
            item.pop("after_snapshot_json", "{}"),
            {},
        )
        return item

    def record_audit(
        self,
        *,
        entity_type,
        entity_id,
        event_type,
        campaign_id="",
        severity="INFO",
        actor="SYSTEM",
        message="",
        snapshot=None,
        audit_id=None,
    ):
        severity = str(severity or "INFO").strip().upper()
        if severity not in _SEVERITIES:
            raise ValueError("WORKFLOW_AUDIT_SEVERITY_INVALID")

        entity_type = str(entity_type or "").strip().upper()
        entity_id = str(entity_id or "").strip()
        event_type = str(event_type or "").strip().upper()
        if not entity_type:
            raise ValueError("WORKFLOW_AUDIT_ENTITY_TYPE_REQUIRED")
        if not entity_id:
            raise ValueError("WORKFLOW_AUDIT_ENTITY_ID_REQUIRED")
        if not event_type:
            raise ValueError("WORKFLOW_AUDIT_EVENT_TYPE_REQUIRED")

        audit_id = str(
            audit_id or f"AUDIT-{uuid.uuid4().hex}"
        ).strip()
        now = self._now()

        with self.store._connect() as conn:
            conn.execute(
                """
                INSERT INTO marketing_workflow_audit_events (
                    audit_id,
                    campaign_id,
                    entity_type,
                    entity_id,
                    event_type,
                    severity,
                    actor,
                    message,
                    snapshot_json,
                    created_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    audit_id,
                    str(campaign_id or ""),
                    entity_type,
                    entity_id,
                    event_type,
                    severity,
                    str(actor or "SYSTEM"),
                    str(message or ""),
                    self._canonical_json(snapshot or {}),
                    now,
                ),
            )
            conn.commit()

        return self.get_audit(audit_id)

    def get_audit(self, audit_id):
        with self.store._connect() as conn:
            row = conn.execute(
                """
                SELECT *
                FROM marketing_workflow_audit_events
                WHERE audit_id = ?
                LIMIT 1
                """,
                (str(audit_id),),
            ).fetchone()
        return self._audit_row(row)

    def list_audits(
        self,
        *,
        campaign_id=None,
        entity_type=None,
        entity_id=None,
        severity=None,
        limit=200,
    ):
        clauses = []
        params = []

        if campaign_id is not None:
            clauses.append("campaign_id = ?")
            params.append(str(campaign_id))
        if entity_type is not None:
            clauses.append("entity_type = ?")
            params.append(str(entity_type).strip().upper())
        if entity_id is not None:
            clauses.append("entity_id = ?")
            params.append(str(entity_id))
        if severity is not None:
            sev = str(severity).strip().upper()
            if sev not in _SEVERITIES:
                raise ValueError("WORKFLOW_AUDIT_SEVERITY_INVALID")
            clauses.append("severity = ?")
            params.append(sev)

        where_sql = (
            " WHERE " + " AND ".join(clauses)
            if clauses
            else ""
        )

        with self.store._connect() as conn:
            rows = conn.execute(
                f"""
                SELECT *
                FROM marketing_workflow_audit_events
                {where_sql}
                ORDER BY created_at DESC, audit_id DESC
                LIMIT ?
                """,
                (
                    *params,
                    max(1, min(int(limit), 1000)),
                ),
            ).fetchall()

        return [self._audit_row(row) for row in rows]

    def _record_recovery(
        self,
        *,
        campaign_id,
        entity_type,
        entity_id,
        action_type,
        status,
        reason,
        actor,
        before_snapshot,
        after_snapshot,
    ):
        status = str(status).strip().upper()
        if status not in _RECOVERY_STATUSES:
            raise ValueError("RECOVERY_STATUS_INVALID")

        recovery_id = f"RECOVERY-{uuid.uuid4().hex}"
        now = self._now()
        completed_at = (
            now
            if status in {"COMPLETED", "BLOCKED", "FAILED"}
            else None
        )

        with self.store._connect() as conn:
            conn.execute(
                """
                INSERT INTO marketing_recovery_actions (
                    recovery_id,
                    campaign_id,
                    entity_type,
                    entity_id,
                    action_type,
                    status,
                    reason,
                    actor,
                    before_snapshot_json,
                    after_snapshot_json,
                    created_at,
                    completed_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    recovery_id,
                    str(campaign_id or ""),
                    str(entity_type).upper(),
                    str(entity_id),
                    str(action_type).upper(),
                    status,
                    str(reason or ""),
                    str(actor or "SYSTEM"),
                    self._canonical_json(before_snapshot or {}),
                    self._canonical_json(after_snapshot or {}),
                    now,
                    completed_at,
                ),
            )
            conn.commit()

        return self.get_recovery(recovery_id)

    def get_recovery(self, recovery_id):
        with self.store._connect() as conn:
            row = conn.execute(
                """
                SELECT *
                FROM marketing_recovery_actions
                WHERE recovery_id = ?
                LIMIT 1
                """,
                (str(recovery_id),),
            ).fetchone()
        return self._recovery_row(row)

    def list_recoveries(
        self,
        *,
        campaign_id=None,
        entity_id=None,
        limit=200,
    ):
        clauses = []
        params = []
        if campaign_id is not None:
            clauses.append("campaign_id = ?")
            params.append(str(campaign_id))
        if entity_id is not None:
            clauses.append("entity_id = ?")
            params.append(str(entity_id))

        where_sql = (
            " WHERE " + " AND ".join(clauses)
            if clauses
            else ""
        )

        with self.store._connect() as conn:
            rows = conn.execute(
                f"""
                SELECT *
                FROM marketing_recovery_actions
                {where_sql}
                ORDER BY created_at DESC, recovery_id DESC
                LIMIT ?
                """,
                (
                    *params,
                    max(1, min(int(limit), 1000)),
                ),
            ).fetchall()
        return [self._recovery_row(row) for row in rows]

    def scan_campaign_integrity(self, campaign_id):
        snapshot = self.dashboard.build_campaign_snapshot(
            campaign_id
        )
        issues = []

        for job in snapshot["pipeline"]["publisher_jobs"]:
            validation = self.publisher.validate_job(
                job["job_id"]
            )
            if not validation["valid"]:
                issues.append({
                    "entity_type": "PUBLISHER_JOB",
                    "entity_id": job["job_id"],
                    "code": validation["reason"],
                    "severity": "ERROR",
                })

        for item in snapshot["pipeline"]["queue"]:
            if item["status"] == "FAILED":
                issues.append({
                    "entity_type": "PUBLISH_QUEUE",
                    "entity_id": item["queue_id"],
                    "code": item.get("last_error") or "QUEUE_FAILED",
                    "severity": "ERROR",
                })
            elif item["status"] == "CLAIMED":
                expires = item.get("claim_expires_at")
                if expires and expires <= self._now():
                    issues.append({
                        "entity_type": "PUBLISH_QUEUE",
                        "entity_id": item["queue_id"],
                        "code": "CLAIM_EXPIRED",
                        "severity": "WARN",
                    })

        result = {
            "campaign_id": campaign_id,
            "ok": not issues,
            "issue_count": len(issues),
            "issues": issues,
            "summary": snapshot["summary"],
        }

        self.record_audit(
            campaign_id=campaign_id,
            entity_type="CAMPAIGN",
            entity_id=campaign_id,
            event_type="INTEGRITY_SCAN",
            severity="INFO" if not issues else "WARN",
            message=(
                "Campaign integrity scan complete."
                if not issues
                else f"Campaign integrity scan found {len(issues)} issue(s)."
            ),
            snapshot=result,
        )
        return result

    def recover_expired_claims(
        self,
        *,
        now=None,
        actor="SYSTEM",
    ):
        now_iso = self.queue._iso_utc(now)
        before = self.queue.list_items(limit=1000)
        expired = [
            item
            for item in before
            if (
                item["status"] == "CLAIMED"
                and item.get("claim_expires_at")
                and item["claim_expires_at"] <= now_iso
            )
        ]

        self.queue._requeue_expired_claims(now_iso)

        # A lease expiration means the worker never completed the claim.
        # Return that claim attempt to the budget so recovery can retry.
        if expired:
            with self.store._connect() as conn:
                for item in expired:
                    conn.execute(
                        """
                        UPDATE marketing_publish_queue
                        SET attempt_count = CASE
                            WHEN attempt_count > 0
                            THEN attempt_count - 1
                            ELSE 0
                        END,
                            updated_at = ?
                        WHERE queue_id = ?
                          AND status = 'RETRY_WAIT'
                        """,
                        (
                            now_iso,
                            item["queue_id"],
                        ),
                    )
                conn.commit()

        actions = []
        for item in expired:
            after = self.queue.get(item["queue_id"])
            campaign_id = ""
            job = self.publisher.get_job(item["job_id"])
            if job:
                campaign_id = job.get("campaign_id", "")

            actions.append(
                self._record_recovery(
                    campaign_id=campaign_id,
                    entity_type="PUBLISH_QUEUE",
                    entity_id=item["queue_id"],
                    action_type="RECOVER_EXPIRED_CLAIM",
                    status="COMPLETED",
                    reason="CLAIM_EXPIRED",
                    actor=actor,
                    before_snapshot=item,
                    after_snapshot=after,
                )
            )
            self.record_audit(
                campaign_id=campaign_id,
                entity_type="PUBLISH_QUEUE",
                entity_id=item["queue_id"],
                event_type="CLAIM_RECOVERED",
                severity="WARN",
                actor=actor,
                message="Expired queue claim returned to RETRY_WAIT.",
                snapshot=after,
            )

        return {
            "recovered_count": len(actions),
            "actions": actions,
        }

    def recover_failed_queue(
        self,
        queue_id,
        *,
        actor="SYSTEM",
        next_attempt_at=None,
    ):
        item = self.queue.get(queue_id)
        if item is None:
            raise ValueError("PUBLISH_QUEUE_NOT_FOUND")
        if item["status"] != "FAILED":
            raise ValueError("RECOVERY_REQUIRES_FAILED_QUEUE")

        job_validation = self.publisher.validate_job(
            item["job_id"]
        )

        job = self.publisher.get_job(item["job_id"])
        campaign_id = (
            job.get("campaign_id", "")
            if job
            else ""
        )

        if not job_validation["valid"]:
            action = self._record_recovery(
                campaign_id=campaign_id,
                entity_type="PUBLISH_QUEUE",
                entity_id=queue_id,
                action_type="RETRY_FAILED_QUEUE",
                status="BLOCKED",
                reason=job_validation["reason"],
                actor=actor,
                before_snapshot=item,
                after_snapshot=item,
            )
            self.record_audit(
                campaign_id=campaign_id,
                entity_type="PUBLISH_QUEUE",
                entity_id=queue_id,
                event_type="RECOVERY_BLOCKED",
                severity="ERROR",
                actor=actor,
                message=job_validation["reason"],
                snapshot=item,
            )
            return {
                "recovered": False,
                "reason": job_validation["reason"],
                "action": action,
                "queue": item,
            }

        next_attempt = self.queue._iso_utc(
            next_attempt_at
        )
        now = self.queue._iso_utc()

        with self.store._connect() as conn:
            conn.execute(
                """
                UPDATE marketing_publish_queue
                SET status = 'RETRY_WAIT',
                    attempt_count = 0,
                    next_attempt_at = ?,
                    claim_token = '',
                    claimed_by = '',
                    claimed_at = NULL,
                    claim_expires_at = NULL,
                    last_error = '',
                    updated_at = ?
                WHERE queue_id = ?
                  AND status = 'FAILED'
                """,
                (
                    next_attempt,
                    now,
                    str(queue_id),
                ),
            )
            conn.commit()

        after = self.queue.get(queue_id)
        action = self._record_recovery(
            campaign_id=campaign_id,
            entity_type="PUBLISH_QUEUE",
            entity_id=queue_id,
            action_type="RETRY_FAILED_QUEUE",
            status="COMPLETED",
            reason="VALIDATION_PASSED",
            actor=actor,
            before_snapshot=item,
            after_snapshot=after,
        )
        self.record_audit(
            campaign_id=campaign_id,
            entity_type="PUBLISH_QUEUE",
            entity_id=queue_id,
            event_type="QUEUE_RECOVERED",
            severity="WARN",
            actor=actor,
            message="FAILED queue restored to RETRY_WAIT after validation.",
            snapshot=after,
        )
        return {
            "recovered": True,
            "reason": "RECOVERY_COMPLETED",
            "action": action,
            "queue": after,
        }

    def build_operational_history(self, campaign_id):
        self.dashboard.build_campaign_snapshot(
            campaign_id
        )
        return {
            "campaign_id": campaign_id,
            "audits": self.list_audits(
                campaign_id=campaign_id,
                limit=1000,
            ),
            "recoveries": self.list_recoveries(
                campaign_id=campaign_id,
                limit=1000,
            ),
        }
