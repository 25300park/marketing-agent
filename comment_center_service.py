from __future__ import annotations

import hashlib

from src.foundations.comment_center_contracts import (
    CONTRACT_VERSION,
    validate_classification,
    validate_comment_input,
    validate_comment_state,
    validate_reply_draft_state,
)


class CommentCenterService:
    def __init__(self, store):
        self.store = store

    @staticmethod
    def authority():
        return {
            "provider_network_authority": False,
            "external_reply_authority": False,
            "publisher_job_authority": False,
            "crm_lead_creation_authority": False,
            "attribution_mutation_authority": False,
            "marketing_metric_mutation_authority": False,
            "background_collection_authority": False,
        }

    def receive_comment(self, payload):
        item = validate_comment_input(payload)

        result = self.store.append_comment(
            {
                **item,
                "state": "RECEIVED",
            }
        )

        comment = result["comment"]

        if result["created"]:
            self.store.append_audit(
                comment["comment_id"],
                "COMMENT_RECEIVED",
                {
                    "provider":
                        comment["provider"],
                    "provider_comment_id":
                        comment[
                            "provider_comment_id"
                        ],
                    "provider_object_id":
                        comment[
                            "provider_object_id"
                        ],
                    "campaign_id":
                        comment.get(
                            "campaign_id"
                        )
                        or "",
                    "content_id":
                        comment.get(
                            "content_id"
                        )
                        or "",
                },
            )

        return {
            "result":
                (
                    "CREATED"
                    if result["created"]
                    else "DUPLICATE"
                ),
            "comment": comment,
            "authority": self.authority(),
        }

    def get_comment(self, comment_id):
        comment = self.store.get_comment(
            comment_id
        )

        if not comment:
            raise ValueError(
                "COMMENT_NOT_FOUND"
            )

        return {
            "comment": comment,
            "classifications":
                self.store.list_classifications(
                    comment_id
                ),
            "reply_drafts":
                self.store.list_reply_drafts(
                    comment_id
                ),
            "audit":
                self.store.list_audit(
                    comment_id
                ),
            "authority": self.authority(),
        }

    def list_comments(self, **filters):
        return {
            "contract_version":
                CONTRACT_VERSION,
            "items":
                self.store.list_comments(
                    **filters
                ),
            "authority": self.authority(),
        }

    def classify_comment(
        self,
        comment_id,
        payload,
    ):
        comment = self.store.get_comment(
            comment_id
        )

        if not comment:
            raise ValueError(
                "COMMENT_NOT_FOUND"
            )

        saved = self.store.append_classification(
            comment_id,
            validate_classification(
                payload
            ),
        )

        if (
            saved["moderation_state"]
            in (
                "REVIEW_REQUIRED",
                "BLOCKED",
            )
            or saved["urgency"]
            == "HIGH"
        ):
            state = "REVIEW_REQUIRED"
        else:
            state = "CLASSIFIED"

        self.store.set_comment_state(
            comment_id,
            state,
        )

        self.store.append_audit(
            comment_id,
            "COMMENT_CLASSIFIED",
            {
                "classification_id":
                    saved[
                        "classification_id"
                    ],
                "intent":
                    saved["intent"],
                "sentiment":
                    saved["sentiment"],
                "urgency":
                    saved["urgency"],
                "lead_candidate":
                    saved[
                        "lead_candidate"
                    ],
                "moderation_state":
                    saved[
                        "moderation_state"
                    ],
            },
        )

        return {
            "classification": saved,
            "comment_state": state,
            "lead_created": False,
            "external_reply_sent": False,
            "authority": self.authority(),
        }

    def create_reply_draft(
        self,
        comment_id,
        payload,
    ):
        comment = self.store.get_comment(
            comment_id
        )

        if not comment:
            raise ValueError(
                "COMMENT_NOT_FOUND"
            )

        payload = dict(payload or {})
        draft_text = str(
            payload.get("draft_text")
            or ""
        ).strip()

        if not draft_text:
            raise ValueError(
                "COMMENT_REPLY_DRAFT_TEXT_REQUIRED"
            )

        previous = self.store.list_reply_drafts(
            comment_id
        )

        supersedes = (
            previous[-1]["draft_id"]
            if previous
            else ""
        )

        fingerprint = hashlib.sha256(
            (
                str(comment_id)
                + "|"
                + draft_text
                + "|"
                + supersedes
            ).encode("utf-8")
        ).hexdigest()

        saved = self.store.append_reply_draft(
            comment_id,
            {
                "draft_text": draft_text,
                "state": "DRAFT",
                "actor": str(
                    payload.get("actor")
                    or ""
                ),
                "note": str(
                    payload.get("note")
                    or ""
                ),
                "supersedes_draft_id":
                    supersedes,
                "fingerprint": fingerprint,
            },
        )

        if supersedes:
            self.store.set_reply_draft_state(
                supersedes,
                "SUPERSEDED",
                actor=str(
                    payload.get("actor")
                    or ""
                ),
                note=(
                    "Superseded by "
                    + saved["draft_id"]
                ),
            )

        self.store.set_comment_state(
            comment_id,
            "DRAFT_READY",
        )

        self.store.append_audit(
            comment_id,
            "COMMENT_REPLY_DRAFT_CREATED",
            {
                "draft_id":
                    saved["draft_id"],
                "state":
                    saved["state"],
                "supersedes_draft_id":
                    supersedes,
            },
        )

        return {
            "reply_draft": saved,
            "external_reply_sent": False,
            "provider_network_used": False,
            "authority": self.authority(),
        }

    def set_reply_draft_state(
        self,
        draft_id,
        payload,
    ):
        current = self.store.get_reply_draft(
            draft_id
        )

        if not current:
            raise ValueError(
                "COMMENT_REPLY_DRAFT_NOT_FOUND"
            )

        payload = dict(payload or {})
        state = validate_reply_draft_state(
            payload.get("state")
        )

        saved = self.store.set_reply_draft_state(
            draft_id,
            state,
            actor=str(
                payload.get("actor")
                or ""
            ),
            note=str(
                payload.get("note")
                or ""
            ),
        )

        self.store.append_audit(
            saved["comment_id"],
            "COMMENT_REPLY_DRAFT_STATE_CHANGED",
            {
                "draft_id": draft_id,
                "state": state,
                "actor": str(
                    payload.get("actor")
                    or ""
                ),
            },
        )

        return {
            "reply_draft": saved,
            "external_reply_sent": False,
            "provider_network_used": False,
            "authority": self.authority(),
        }

    def set_comment_state(
        self,
        comment_id,
        state,
    ):
        if not self.store.get_comment(
            comment_id
        ):
            raise ValueError(
                "COMMENT_NOT_FOUND"
            )

        state = validate_comment_state(
            state
        )

        saved = self.store.set_comment_state(
            comment_id,
            state,
        )

        self.store.append_audit(
            comment_id,
            "COMMENT_STATE_CHANGED",
            {
                "state": state,
            },
        )

        return {
            "comment": saved,
            "authority": self.authority(),
        }

    def downstream_advisory(
        self,
        comment_id,
    ):
        comment = self.store.get_comment(
            comment_id
        )

        if not comment:
            raise ValueError(
                "COMMENT_NOT_FOUND"
            )

        classification = (
            self.store
            .latest_classification(
                comment_id
            )
        )

        if not classification:
            return {
                "comment_id":
                    str(comment_id),
                "status":
                    "INSUFFICIENT_CLASSIFICATION",
                "lead_candidate":
                    "UNKNOWN",
                "lead_created":
                    False,
                "raw_comment_included":
                    False,
                "authority":
                    self.authority(),
            }

        return {
            "comment_id":
                str(comment_id),
            "provider":
                comment["provider"],
            "provider_comment_id":
                comment[
                    "provider_comment_id"
                ],
            "provider_object_id":
                comment[
                    "provider_object_id"
                ],
            "campaign_id":
                comment.get(
                    "campaign_id"
                )
                or "",
            "content_id":
                comment.get(
                    "content_id"
                )
                or "",
            "content_version":
                comment.get(
                    "content_version"
                )
                or "",
            "channel":
                comment.get("channel")
                or "",
            "classification_id":
                classification[
                    "classification_id"
                ],
            "intent":
                classification["intent"],
            "sentiment":
                classification[
                    "sentiment"
                ],
            "urgency":
                classification["urgency"],
            "lead_candidate":
                classification[
                    "lead_candidate"
                ],
            "moderation_state":
                classification[
                    "moderation_state"
                ],
            "evidence_refs":
                classification[
                    "evidence_refs"
                ],
            "lead_created": False,
            "raw_comment_included": False,
            "authority": self.authority(),
        }
