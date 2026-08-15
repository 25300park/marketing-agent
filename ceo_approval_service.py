# -*- coding: utf-8 -*-
"""
Phase 2-H — CEO Approval Workflow

Production-grade CEO approval object bound to the exact:
- QA PASS review
- content_id + content_version + content_hash
- Phase 2-F evidence_hash
- canonical QA decision hash

This service is intentionally separate from the Phase 1 legacy/global
approval flags. It does not publish content. Phase 2-I Publisher Job Model
will consume APPROVED approvals.
"""

from __future__ import annotations

import hashlib
import json
import uuid

from qa_production_service import QAProductionService


_ALLOWED_STATUSES = {
    "PENDING",
    "APPROVED",
    "REJECTED",
    "REVOKED",
}


class CEOApprovalService:
    def __init__(self, store):
        self.store = store
        self.qa_service = QAProductionService(store)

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
    def _normalize_actor(actor):
        value = str(actor or "").strip()
        if value != "CEO":
            raise ValueError("CEO_APPROVAL_ACTOR_REQUIRED")
        return value

    @staticmethod
    def _row(row):
        if row is None:
            return None
        item = dict(row)
        item["approved_for_publish"] = (
            item.get("status") == "APPROVED"
        )
        return item

    @classmethod
    def _qa_decision_payload(cls, review):
        return {
            "review_id": review["review_id"],
            "content_id": review["content_id"],
            "content_version": int(review["content_version"]),
            "content_hash": review["content_hash"],
            "evidence_hash": review["evidence_hash"],
            "status": review["status"],
            "reason": review.get("reason", ""),
            "findings": review.get("findings", []),
            "reviewer_agent_id": review.get(
                "reviewer_agent_id",
                "",
            ),
            "decided_at": review.get("decided_at"),
        }

    @classmethod
    def _qa_decision_hash(cls, review):
        return cls._sha256_json(
            cls._qa_decision_payload(review)
        )

    def _load_qa_pass(self, review_id):
        review = self.qa_service.get_review(
            review_id
        )
        if review is None:
            raise ValueError("QA_REVIEW_NOT_FOUND")
        if review.get("status") != "PASS":
            raise ValueError("CEO_APPROVAL_REQUIRES_QA_PASS")
        if str(
            review.get("reviewer_agent_id", "")
        ) not in {"09", "Agent 09"}:
            raise ValueError("CEO_APPROVAL_REQUIRES_AGENT09_QA")
        return review

    def _assert_current_binding(self, approval):
        review = self._load_qa_pass(
            approval["review_id"]
        )

        if (
            self._qa_decision_hash(review)
            != approval["qa_decision_hash"]
        ):
            raise ValueError("CEO_QA_DECISION_CHANGED")

        if (
            str(review["content_id"])
            != str(approval["content_id"])
            or int(review["content_version"])
            != int(approval["content_version"])
        ):
            raise ValueError("CEO_QA_BINDING_MISMATCH")

        if (
            str(review["content_hash"])
            != str(approval["content_hash"])
        ):
            raise ValueError("CEO_CONTENT_HASH_CHANGED")

        if (
            str(review["evidence_hash"])
            != str(approval["evidence_hash"])
        ):
            raise ValueError("CEO_EVIDENCE_HASH_CHANGED")

        prepared = self.qa_service._build_snapshot(
            approval["content_id"],
            approval["content_version"],
        )

        if (
            str(prepared["content"]["content_hash"])
            != str(approval["content_hash"])
        ):
            raise ValueError("CEO_CONTENT_HASH_CHANGED")

        if (
            str(prepared["evidence_hash"])
            != str(approval["evidence_hash"])
        ):
            raise ValueError("CEO_EVIDENCE_CHANGED")

        return {
            "review": review,
            "prepared": prepared,
        }

    def create_approval(self, review_id, payload=None):
        payload = dict(payload or {})
        actor = self._normalize_actor(
            payload.get("actor", "CEO")
        )
        review = self._load_qa_pass(review_id)

        prepared = self.qa_service._build_snapshot(
            review["content_id"],
            review["content_version"],
        )

        if (
            str(prepared["content"]["content_hash"])
            != str(review["content_hash"])
        ):
            raise ValueError("CEO_CONTENT_HASH_CHANGED")

        if (
            str(prepared["evidence_hash"])
            != str(review["evidence_hash"])
        ):
            raise ValueError("CEO_EVIDENCE_CHANGED")

        approval_id = str(
            payload.get("approval_id")
            or f"CEO-{uuid.uuid4().hex}"
        ).strip()
        if not approval_id:
            raise ValueError("CEO_APPROVAL_ID_REQUIRED")

        qa_hash = self._qa_decision_hash(review)
        now = self.store._now()

        with self.store._connect() as conn:
            by_review = conn.execute(
                """
                SELECT *
                FROM marketing_ceo_approvals
                WHERE review_id = ?
                LIMIT 1
                """,
                (str(review_id),),
            ).fetchone()

            if by_review is not None:
                item = self._row(by_review)
                same = (
                    str(item["content_id"])
                    == str(review["content_id"])
                    and int(item["content_version"])
                    == int(review["content_version"])
                    and str(item["content_hash"])
                    == str(review["content_hash"])
                    and str(item["evidence_hash"])
                    == str(review["evidence_hash"])
                    and str(item["qa_decision_hash"])
                    == qa_hash
                )
                if not same:
                    raise ValueError(
                        "CEO_APPROVAL_REVIEW_CONFLICT"
                    )
                item["idempotent"] = True
                return item

            by_id = conn.execute(
                """
                SELECT *
                FROM marketing_ceo_approvals
                WHERE approval_id = ?
                LIMIT 1
                """,
                (approval_id,),
            ).fetchone()

            if by_id is not None:
                raise ValueError(
                    "CEO_APPROVAL_ID_ALREADY_EXISTS"
                )

            conn.execute(
                """
                INSERT INTO marketing_ceo_approvals (
                    approval_id,
                    review_id,
                    content_id,
                    campaign_id,
                    content_version,
                    content_hash,
                    evidence_hash,
                    qa_decision_hash,
                    status,
                    note,
                    actor,
                    created_at,
                    decided_at,
                    revoked_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'PENDING', ?, ?, ?, NULL, NULL)
                """,
                (
                    approval_id,
                    str(review_id),
                    str(review["content_id"]),
                    str(prepared["workflow"]["campaign_id"]),
                    int(review["content_version"]),
                    str(review["content_hash"]),
                    str(review["evidence_hash"]),
                    qa_hash,
                    str(payload.get("note", "")),
                    actor,
                    now,
                ),
            )
            conn.commit()

        item = self.get_approval(approval_id)
        item["idempotent"] = False
        return item

    def get_approval(self, approval_id):
        with self.store._connect() as conn:
            row = conn.execute(
                """
                SELECT *
                FROM marketing_ceo_approvals
                WHERE approval_id = ?
                LIMIT 1
                """,
                (str(approval_id),),
            ).fetchone()
        return self._row(row)

    def list_approvals(
        self,
        content_id,
        content_version=None,
        status=None,
    ):
        clauses = ["content_id = ?"]
        params = [str(content_id)]

        if content_version is not None:
            clauses.append("content_version = ?")
            params.append(int(content_version))

        if status is not None:
            status = str(status).strip().upper()
            if status not in _ALLOWED_STATUSES:
                raise ValueError(
                    "CEO_APPROVAL_STATUS_INVALID"
                )
            clauses.append("status = ?")
            params.append(status)

        with self.store._connect() as conn:
            rows = conn.execute(
                f"""
                SELECT *
                FROM marketing_ceo_approvals
                WHERE {' AND '.join(clauses)}
                ORDER BY created_at ASC, approval_id ASC
                """,
                tuple(params),
            ).fetchall()

        return [self._row(row) for row in rows]

    def latest_approval(self, content_id):
        with self.store._connect() as conn:
            row = conn.execute(
                """
                SELECT *
                FROM marketing_ceo_approvals
                WHERE content_id = ?
                ORDER BY created_at DESC, approval_id DESC
                LIMIT 1
                """,
                (str(content_id),),
            ).fetchone()
        return self._row(row)

    def decide(
        self,
        approval_id,
        *,
        approved,
        note="",
        actor="CEO",
    ):
        actor = self._normalize_actor(actor)
        approval = self.get_approval(approval_id)

        if approval is None:
            raise ValueError("CEO_APPROVAL_NOT_FOUND")
        if approval["status"] != "PENDING":
            raise ValueError(
                "CEO_APPROVAL_ALREADY_DECIDED"
            )

        self._assert_current_binding(approval)

        new_status = (
            "APPROVED"
            if bool(approved)
            else "REJECTED"
        )
        now = self.store._now()

        with self.store._connect() as conn:
            current = conn.execute(
                """
                SELECT status
                FROM marketing_ceo_approvals
                WHERE approval_id = ?
                LIMIT 1
                """,
                (str(approval_id),),
            ).fetchone()

            if current is None:
                raise ValueError(
                    "CEO_APPROVAL_NOT_FOUND"
                )
            if str(current["status"]) != "PENDING":
                raise ValueError(
                    "CEO_APPROVAL_ALREADY_DECIDED"
                )

            conn.execute(
                """
                UPDATE marketing_ceo_approvals
                SET status = ?,
                    note = ?,
                    actor = ?,
                    decided_at = ?
                WHERE approval_id = ?
                """,
                (
                    new_status,
                    str(note),
                    actor,
                    now,
                    str(approval_id),
                ),
            )
            conn.commit()

        return self.get_approval(approval_id)

    def revoke(
        self,
        approval_id,
        *,
        note="",
        actor="CEO",
    ):
        actor = self._normalize_actor(actor)
        approval = self.get_approval(approval_id)

        if approval is None:
            raise ValueError("CEO_APPROVAL_NOT_FOUND")
        if approval["status"] != "APPROVED":
            raise ValueError(
                "CEO_APPROVAL_REVOKE_REQUIRES_APPROVED"
            )

        now = self.store._now()

        with self.store._connect() as conn:
            current = conn.execute(
                """
                SELECT status
                FROM marketing_ceo_approvals
                WHERE approval_id = ?
                LIMIT 1
                """,
                (str(approval_id),),
            ).fetchone()

            if current is None:
                raise ValueError(
                    "CEO_APPROVAL_NOT_FOUND"
                )
            if str(current["status"]) != "APPROVED":
                raise ValueError(
                    "CEO_APPROVAL_REVOKE_REQUIRES_APPROVED"
                )

            conn.execute(
                """
                UPDATE marketing_ceo_approvals
                SET status = 'REVOKED',
                    note = ?,
                    actor = ?,
                    revoked_at = ?
                WHERE approval_id = ?
                """,
                (
                    str(note),
                    actor,
                    now,
                    str(approval_id),
                ),
            )
            conn.commit()

        return self.get_approval(approval_id)

    def get_publish_authorization(
        self,
        content_id,
        content_version=None,
    ):
        workflow = self.store.get_content_workflow(
            content_id
        )
        if workflow is None:
            raise ValueError(
                "CONTENT_WORKFLOW_NOT_FOUND"
            )

        current_version = int(
            workflow.get("current_version", 0) or 0
        )
        if content_version is None:
            content_version = current_version
        content_version = int(content_version)

        if content_version != current_version:
            return {
                "authorized": False,
                "reason": "CEO_APPROVAL_STALE_CONTENT_VERSION",
                "approval": None,
            }

        approvals = self.list_approvals(
            content_id,
            content_version,
            status="APPROVED",
        )
        if not approvals:
            return {
                "authorized": False,
                "reason": "CEO_APPROVAL_REQUIRED",
                "approval": None,
            }

        approval = approvals[-1]

        try:
            self._assert_current_binding(approval)
        except ValueError as exc:
            return {
                "authorized": False,
                "reason": str(exc),
                "approval": approval,
            }

        return {
            "authorized": True,
            "reason": "APPROVED_FOR_PUBLISH",
            "approval": approval,
        }
