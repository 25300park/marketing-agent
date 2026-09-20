# -*- coding: utf-8 -*-
"""
Phase 2-G — QA Production Workflow

Canonical, content-version-bound QA review workflow for Agent 09.
A QA decision is bound to:
- exact content_id + content_version + content_hash
- exact evidence snapshot hash produced by Phase 2-F

The service fails closed when content or evidence changes between review
creation and decision. REVISE automatically creates a revision request.
It does not grant CEO approval and does not publish content.
"""

from __future__ import annotations

import hashlib
import json
import re
import uuid

from fact_binding_service import FactBindingService


_ALLOWED_DECISIONS = {"PASS", "REVISE", "BLOCK"}


class QAProductionService:
    def __init__(self, store, agent_executor=None):
        self.store = store
        self.agent_executor = agent_executor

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
    def _review_row(row):
        if row is None:
            return None
        item = dict(row)
        try:
            item["findings"] = json.loads(
                item.pop("findings_json", "[]") or "[]"
            )
        except Exception:
            item["findings"] = []
        try:
            item["evidence_snapshot"] = json.loads(
                item.pop("evidence_snapshot_json", "{}") or "{}"
            )
        except Exception:
            item["evidence_snapshot"] = {}
        return item

    @staticmethod
    def _revision_row(row):
        if row is None:
            return None
        item = dict(row)
        try:
            item["findings"] = json.loads(
                item.pop("findings_json", "[]") or "[]"
            )
        except Exception:
            item["findings"] = []
        return item


    def _composer_snapshot_binding(self, workflow):
        metadata = workflow.get("metadata") or {}
        if not isinstance(metadata, dict):
            raise ValueError("CONTENT_METADATA_INVALID")

        snapshot = metadata.get("composer_snapshot")
        declared_hash = str(
            metadata.get("composer_snapshot_hash") or ""
        ).strip()

        if snapshot is None:
            if declared_hash:
                raise ValueError("COMPOSER_SNAPSHOT_HASH_WITHOUT_SNAPSHOT")
            return {
                "present": False,
                "snapshot": None,
                "hash": "",
            }

        if not isinstance(snapshot, dict):
            raise ValueError("COMPOSER_SNAPSHOT_INVALID")

        actual_hash = self._sha256_json(snapshot)

        if declared_hash and declared_hash != actual_hash:
            raise ValueError("COMPOSER_SNAPSHOT_HASH_MISMATCH")

        return {
            "present": True,
            "snapshot": snapshot,
            "hash": actual_hash,
        }

    def _build_snapshot(self, content_id, content_version=None):
        workflow = self.store.get_content_workflow(content_id)
        if workflow is None:
            raise ValueError("CONTENT_WORKFLOW_NOT_FOUND")

        if workflow.get("workflow_status") != "REVIEW_READY":
            raise ValueError("QA_REQUIRES_REVIEW_READY_CONTENT")

        current_version = int(workflow.get("current_version", 0) or 0)
        if current_version < 1:
            raise ValueError("QA_CONTENT_VERSION_REQUIRED")

        if content_version is None:
            content_version = current_version
        content_version = int(content_version)

        if content_version != current_version:
            raise ValueError("QA_STALE_CONTENT_VERSION")

        content = self.store.get_content_object(
            content_id,
            content_version,
        )
        if content is None:
            raise ValueError("CONTENT_VERSION_NOT_FOUND")

        evidence = FactBindingService(
            self.store
        ).prepare_for_qa(
            content_id,
            content_version,
        )

        if not evidence.get("ready_for_qa"):
            raise ValueError("QA_EVIDENCE_NOT_READY")

        composer_binding = self._composer_snapshot_binding(
            workflow
        )

        snapshot = {
            "content_id": content_id,
            "content_version": content_version,
            "content_hash": str(content.get("content_hash", "")),
            "campaign_id": str(workflow.get("campaign_id", "")),
            "evidence": evidence,
            "composer_snapshot_hash": composer_binding["hash"],
        }

        evidence_binding = evidence
        if composer_binding["present"]:
            evidence_binding = {
                "evidence": evidence,
                "composer_snapshot_hash": composer_binding["hash"],
            }

        return {
            "workflow": workflow,
            "content": content,
            "evidence": evidence,
            "composer_snapshot": composer_binding["snapshot"],
            "composer_snapshot_hash": composer_binding["hash"],
            "snapshot": snapshot,
            "evidence_hash": self._sha256_json(evidence_binding),
        }

    def create_review(self, content_id, payload=None):
        payload = dict(payload or {})
        reviewer = str(
            payload.get("reviewer_agent_id", "09")
        ).strip()

        if reviewer not in {"09", "Agent 09"}:
            raise ValueError("QA_REVIEWER_AGENT_09_REQUIRED")

        prepared = self._build_snapshot(
            content_id,
            payload.get("content_version"),
        )

        review_id = str(
            payload.get("review_id")
            or f"QA-{uuid.uuid4().hex}"
        ).strip()

        now = self.store._now()

        with self.store._connect() as conn:
            existing = conn.execute(
                """
                SELECT *
                FROM marketing_qa_reviews
                WHERE review_id = ?
                LIMIT 1
                """,
                (review_id,),
            ).fetchone()

            if existing is not None:
                item = self._review_row(existing)
                same = (
                    item["content_id"] == content_id
                    and int(item["content_version"])
                        == int(prepared["content"]["content_version"])
                    and item["content_hash"]
                        == str(prepared["content"]["content_hash"])
                    and item["evidence_hash"]
                        == prepared["evidence_hash"]
                )
                if not same:
                    raise ValueError("QA_REVIEW_ID_CONFLICT")
                item["idempotent"] = True
                return item

            conn.execute(
                """
                INSERT INTO marketing_qa_reviews (
                    review_id,
                    content_id,
                    campaign_id,
                    content_version,
                    content_hash,
                    evidence_hash,
                    status,
                    reason,
                    findings_json,
                    evidence_snapshot_json,
                    reviewer_agent_id,
                    created_at,
                    decided_at
                )
                VALUES (?, ?, ?, ?, ?, ?, 'PENDING', '', '[]', ?, '09', ?, NULL)
                """,
                (
                    review_id,
                    content_id,
                    str(prepared["workflow"]["campaign_id"]),
                    int(prepared["content"]["content_version"]),
                    str(prepared["content"]["content_hash"]),
                    prepared["evidence_hash"],
                    self._canonical_json(prepared["snapshot"]),
                    now,
                ),
            )
            conn.commit()

        item = self.get_review(review_id)
        item["idempotent"] = False
        return item

    def get_review(self, review_id):
        with self.store._connect() as conn:
            row = conn.execute(
                """
                SELECT *
                FROM marketing_qa_reviews
                WHERE review_id = ?
                LIMIT 1
                """,
                (str(review_id),),
            ).fetchone()
        return self._review_row(row)

    def list_reviews(self, content_id, content_version=None):
        with self.store._connect() as conn:
            if content_version is None:
                rows = conn.execute(
                    """
                    SELECT *
                    FROM marketing_qa_reviews
                    WHERE content_id = ?
                    ORDER BY created_at ASC, review_id ASC
                    """,
                    (str(content_id),),
                ).fetchall()
            else:
                rows = conn.execute(
                    """
                    SELECT *
                    FROM marketing_qa_reviews
                    WHERE content_id = ?
                      AND content_version = ?
                    ORDER BY created_at ASC, review_id ASC
                    """,
                    (str(content_id), int(content_version)),
                ).fetchall()
        return [self._review_row(row) for row in rows]

    def latest_review(self, content_id):
        with self.store._connect() as conn:
            row = conn.execute(
                """
                SELECT *
                FROM marketing_qa_reviews
                WHERE content_id = ?
                ORDER BY created_at DESC, review_id DESC
                LIMIT 1
                """,
                (str(content_id),),
            ).fetchone()
        return self._review_row(row)

    def list_revision_requests(self, content_id, status=None):
        with self.store._connect() as conn:
            if status is None:
                rows = conn.execute(
                    """
                    SELECT *
                    FROM marketing_revision_requests
                    WHERE content_id = ?
                    ORDER BY created_at ASC, revision_id ASC
                    """,
                    (str(content_id),),
                ).fetchall()
            else:
                status = str(status).strip().upper()
                if status not in {"OPEN", "RESOLVED", "CANCELLED"}:
                    raise ValueError("REVISION_STATUS_INVALID")
                rows = conn.execute(
                    """
                    SELECT *
                    FROM marketing_revision_requests
                    WHERE content_id = ?
                      AND status = ?
                    ORDER BY created_at ASC, revision_id ASC
                    """,
                    (str(content_id), status),
                ).fetchall()
        return [self._revision_row(row) for row in rows]

    @staticmethod
    def _extract_json_payload(raw):
        if isinstance(raw, dict):
            return raw

        text = str(raw or "").strip()
        if not text:
            raise ValueError("QA_AGENT_EMPTY_RESPONSE")

        try:
            return json.loads(text)
        except json.JSONDecodeError:
            pass

        match = re.search(
            r"```(?:json)?\s*(\{.*?\})\s*```",
            text,
            flags=re.IGNORECASE | re.DOTALL,
        )
        if match:
            try:
                return json.loads(match.group(1))
            except json.JSONDecodeError:
                pass

        start = text.find("{")
        end = text.rfind("}")
        if start >= 0 and end > start:
            try:
                return json.loads(text[start:end + 1])
            except json.JSONDecodeError:
                pass

        raise ValueError("QA_AGENT_INVALID_JSON")

    @classmethod
    def _normalize_decision(cls, raw):
        data = cls._extract_json_payload(raw)

        status = str(data.get("status", "")).strip().upper()
        if status not in _ALLOWED_DECISIONS:
            raise ValueError("QA_AGENT_INVALID_STATUS")

        reason = str(data.get("reason", "")).strip()
        if not reason:
            raise ValueError("QA_AGENT_REASON_REQUIRED")

        findings = data.get("findings", [])
        if findings is None:
            findings = []
        if not isinstance(findings, list):
            raise ValueError("QA_AGENT_FINDINGS_MUST_BE_LIST")

        normalized_findings = []
        for item in findings:
            if isinstance(item, dict):
                normalized_findings.append(item)
            else:
                normalized_findings.append({
                    "message": str(item)
                })

        return {
            "status": status,
            "reason": reason,
            "findings": normalized_findings,
        }

    def _qa_prompt(self, review):
        snapshot = review.get("evidence_snapshot", {})
        return (
            "You are Agent 09, the QA reviewer. "
            "Review only the supplied content/evidence snapshot. "
            "Do not invent facts. Return JSON only with keys: "
            "status (PASS, REVISE, or BLOCK), reason, findings (array). "
            "PASS is allowed only when every factual claim is supported "
            "by the supplied valid evidence and no unsupported factual "
            "claim is present.\n\n"
            "QA_SNAPSHOT=\n"
            + self._canonical_json(snapshot)
        )

    def _assert_snapshot_unchanged(self, review):
        prepared = self._build_snapshot(
            review["content_id"],
            review["content_version"],
        )

        if (
            str(prepared["content"]["content_hash"])
            != str(review["content_hash"])
        ):
            raise ValueError("QA_CONTENT_HASH_CHANGED")

        if prepared["evidence_hash"] != review["evidence_hash"]:
            raise ValueError("QA_EVIDENCE_CHANGED")

        return prepared

    def run_review(self, review_id):
        review = self.get_review(review_id)
        if review is None:
            raise ValueError("QA_REVIEW_NOT_FOUND")

        if review["status"] != "PENDING":
            raise ValueError("QA_REVIEW_ALREADY_DECIDED")

        self._assert_snapshot_unchanged(review)

        if self.agent_executor is None:
            raise ValueError("QA_AGENT_EXECUTOR_REQUIRED")

        raw = self.agent_executor(
            self._qa_prompt(review)
        )
        decision = self._normalize_decision(raw)

        now = self.store._now()

        with self.store._connect() as conn:
            current = conn.execute(
                """
                SELECT status
                FROM marketing_qa_reviews
                WHERE review_id = ?
                LIMIT 1
                """,
                (str(review_id),),
            ).fetchone()

            if current is None:
                raise ValueError("QA_REVIEW_NOT_FOUND")
            if str(current["status"]) != "PENDING":
                raise ValueError("QA_REVIEW_ALREADY_DECIDED")

            conn.execute(
                """
                UPDATE marketing_qa_reviews
                SET status = ?,
                    reason = ?,
                    findings_json = ?,
                    decided_at = ?
                WHERE review_id = ?
                """,
                (
                    decision["status"],
                    decision["reason"],
                    self._canonical_json(decision["findings"]),
                    now,
                    str(review_id),
                ),
            )

            if decision["status"] == "REVISE":
                revision_id = f"REV-{review_id}"
                conn.execute(
                    """
                    INSERT OR IGNORE INTO marketing_revision_requests (
                        revision_id,
                        review_id,
                        content_id,
                        content_version,
                        status,
                        reason,
                        findings_json,
                        requested_by_agent_id,
                        created_at,
                        resolved_at
                    )
                    VALUES (?, ?, ?, ?, 'OPEN', ?, ?, '09', ?, NULL)
                    """,
                    (
                        revision_id,
                        str(review_id),
                        review["content_id"],
                        int(review["content_version"]),
                        decision["reason"],
                        self._canonical_json(decision["findings"]),
                        now,
                    ),
                )

            conn.commit()

        result = self.get_review(review_id)
        result["revision_requests"] = self.list_revision_requests(
            review["content_id"]
        )
        return result
