# -*- coding: utf-8 -*-
"""Human reconciliation for ambiguous LIVE delivery outcomes."""
from __future__ import annotations
import uuid
from src.foundations.publishing_contracts import sha256_json
from publish_queue_service import PublishQueueService
from publish_state_service import PublishStateService
from workflow_audit_recovery_service import WorkflowAuditRecoveryService

_ALLOWED_ACTORS = {"CEO", "PUBLISHING OPERATOR", "AUTHORIZED PUBLISHING OPERATOR"}


class PublishingReconciliationService:
    def __init__(self, store, *, audit_service=None):
        self.store = store
        self.queue = PublishQueueService(store)
        self.states = PublishStateService(store)
        self.audit = audit_service or WorkflowAuditRecoveryService(store)

    @staticmethod
    def _actor(value):
        actor = str(value or "").strip()
        if actor.upper() not in _ALLOWED_ACTORS:
            raise ValueError("PUBLISH_RECONCILIATION_AUTHORITY_REQUIRED")
        return actor

    @staticmethod
    def _note(value):
        note = str(value or "").strip()
        if not note:
            raise ValueError("PUBLISH_RECONCILIATION_NOTE_REQUIRED")
        return note

    def _resolve(self, queue_id, *, decision, resolved_by, resolution_note, provider_reference=""):
        actor = self._actor(resolved_by)
        note = self._note(resolution_note)
        item = self.queue.get(queue_id)
        if item is None:
            raise ValueError("PUBLISH_QUEUE_NOT_FOUND")
        state = self.states.get_state(queue_id=queue_id)
        if state is None or state.get("current_state") != "UNKNOWN_DELIVERY":
            raise ValueError("PUBLISH_RECONCILIATION_REQUIRES_UNKNOWN_DELIVERY")
        decision = str(decision).strip().upper()
        if decision not in {"DELIVERED", "NOT_DELIVERED"}:
            raise ValueError("PUBLISH_RECONCILIATION_DECISION_INVALID")
        provider_reference = str(provider_reference or "").strip()
        if decision == "DELIVERED" and not provider_reference:
            raise ValueError("PUBLISH_RECONCILIATION_PROVIDER_REFERENCE_REQUIRED")
        resolved_at = self.store._now()
        reconciliation_id = "RECON-" + uuid.uuid4().hex
        canonical = {
            "queue_id": str(queue_id),
            "job_id": item["job_id"],
            "decision": decision,
            "resolved_by": actor,
            "resolution_note": note,
            "provider_reference": provider_reference,
            "resolved_at": resolved_at,
        }
        evidence_hash = sha256_json(canonical)
        target_state = "LIVE_CONFIRMED" if decision == "DELIVERED" else "LIVE_FAILED"
        with self.store._connect() as conn:
            conn.execute(
                """INSERT INTO marketing_publish_reconciliations
                (reconciliation_id,queue_id,job_id,decision,resolved_by,resolution_note,provider_reference,resolved_at,evidence_hash)
                VALUES(?,?,?,?,?,?,?,?,?)""",
                (reconciliation_id,str(queue_id),item["job_id"],decision,actor,note,provider_reference,resolved_at,evidence_hash),
            )
            conn.execute(
                """UPDATE marketing_publish_states
                SET current_state=?, last_error_code=?, retryable=0, updated_at=?
                WHERE queue_id=? AND current_state='UNKNOWN_DELIVERY'""",
                (target_state,"" if decision == "DELIVERED" else "RECONCILED_NOT_DELIVERED",resolved_at,str(queue_id)),
            )
            if conn.total_changes < 2:
                conn.rollback()
                raise ValueError("PUBLISH_RECONCILIATION_CONFLICT")
            conn.commit()
        self.audit.record_audit(
            entity_type="PUBLISH_QUEUE", entity_id=str(queue_id),
            event_type="RECONCILIATION_RESOLVED", actor=actor,
            snapshot={"decision":decision,"reconciliation_id":reconciliation_id,"provider_reference":provider_reference,"evidence_hash":evidence_hash},
        )
        return {
            "reconciliation": self.get(reconciliation_id),
            "publish_state": self.states.get_state(queue_id=queue_id),
        }

    def resolve_delivered(self, queue_id, *, resolved_by, resolution_note, provider_reference):
        return self._resolve(queue_id,decision="DELIVERED",resolved_by=resolved_by,resolution_note=resolution_note,provider_reference=provider_reference)

    def resolve_not_delivered(self, queue_id, *, resolved_by, resolution_note):
        return self._resolve(queue_id,decision="NOT_DELIVERED",resolved_by=resolved_by,resolution_note=resolution_note)

    def get(self, reconciliation_id):
        with self.store._connect() as conn:
            row=conn.execute("SELECT * FROM marketing_publish_reconciliations WHERE reconciliation_id=? LIMIT 1",(str(reconciliation_id),)).fetchone()
        return dict(row) if row is not None else None
