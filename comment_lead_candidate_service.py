from __future__ import annotations

from src.foundations.comment_lead_candidate_contracts import (
    CONTRACT_VERSION,
    candidate_state_for_decision,
    validate_candidate_source,
    validate_review_decision,
)


class CommentLeadCandidateService:
    def __init__(
        self,
        *,
        store,
        comment_service,
    ):
        self.store = store
        self.comment_service = comment_service

    @staticmethod
    def authority():
        return {
            "crm_lead_creation_authority":
                False,
            "crm_status_authority":
                False,
            "sales_assignment_authority":
                False,
            "auto_contact_authority":
                False,
            "attribution_write_authority":
                False,
            "lead_quality_evaluation_authority":
                False,
            "provider_network_authority":
                False,
            "marketing_metric_mutation_authority":
                False,
        }

    def create_from_comment(
        self,
        comment_id,
    ):
        advisory = (
            self.comment_service
            .downstream_advisory(
                comment_id
            )
        )

        item = validate_candidate_source(
            advisory
        )

        result = (
            self.store
            .append_candidate(
                {
                    **item,
                    "state":
                        "PENDING_REVIEW",
                }
            )
        )

        candidate = result[
            "candidate"
        ]

        if result["created"]:
            self.store.append_audit(
                candidate[
                    "candidate_id"
                ],
                "LEAD_CANDIDATE_CREATED",
                {
                    "comment_id":
                        candidate[
                            "comment_id"
                        ],
                    "classification_id":
                        candidate[
                            "classification_id"
                        ],
                    "provider":
                        candidate[
                            "provider"
                        ],
                    "campaign_id":
                        candidate.get(
                            "campaign_id"
                        )
                        or "",
                    "content_id":
                        candidate.get(
                            "content_id"
                        )
                        or "",
                    "lead_candidate":
                        candidate[
                            "lead_candidate"
                        ],
                },
            )

        return {
            "result":
                (
                    "CREATED"
                    if result["created"]
                    else "DUPLICATE"
                ),
            "candidate":
                candidate,
            "crm_lead_created":
                False,
            "attribution_written":
                False,
            "provider_network_used":
                False,
            "authority":
                self.authority(),
        }

    def get_candidate(
        self,
        candidate_id,
    ):
        candidate = (
            self.store
            .get_candidate(
                candidate_id
            )
        )

        if not candidate:
            raise ValueError(
                "LEAD_CANDIDATE_NOT_FOUND"
            )

        return {
            "contract_version":
                CONTRACT_VERSION,
            "candidate":
                candidate,
            "reviews":
                self.store
                .list_reviews(
                    candidate_id
                ),
            "audit":
                self.store
                .list_audit(
                    candidate_id
                ),
            "authority":
                self.authority(),
        }

    def list_candidates(
        self,
        **filters,
    ):
        return {
            "contract_version":
                CONTRACT_VERSION,
            "items":
                self.store
                .list_candidates(
                    **filters
                ),
            "authority":
                self.authority(),
        }

    def review_candidate(
        self,
        candidate_id,
        payload,
    ):
        candidate = (
            self.store
            .get_candidate(
                candidate_id
            )
        )

        if not candidate:
            raise ValueError(
                "LEAD_CANDIDATE_NOT_FOUND"
            )

        if (
            candidate["state"]
            != "PENDING_REVIEW"
        ):
            raise ValueError(
                "LEAD_CANDIDATE_REVIEW_NOT_ALLOWED"
            )

        payload = dict(payload or {})

        decision = validate_review_decision(
            payload.get("decision")
        )

        reviewer_id = str(
            payload.get("reviewer_id")
            or ""
        ).strip()

        if not reviewer_id:
            raise ValueError(
                "LEAD_CANDIDATE_REVIEWER_ID_REQUIRED"
            )

        note = str(
            payload.get("note")
            or ""
        )

        resulting_state = (
            candidate_state_for_decision(
                decision
            )
        )

        review = (
            self.store
            .append_review(
                candidate_id,
                decision=decision,
                reviewer_id=reviewer_id,
                note=note,
                previous_state=
                    candidate["state"],
                resulting_state=
                    resulting_state,
            )
        )

        saved = (
            self.store
            .set_candidate_state(
                candidate_id,
                resulting_state,
            )
        )

        self.store.append_audit(
            candidate_id,
            "LEAD_CANDIDATE_REVIEWED",
            {
                "review_id":
                    review["review_id"],
                "decision":
                    decision,
                "reviewer_id":
                    reviewer_id,
                "resulting_state":
                    resulting_state,
            },
        )

        return {
            "candidate":
                saved,
            "review":
                review,
            "crm_lead_created":
                False,
            "attribution_written":
                False,
            "lead_quality_evaluated":
                False,
            "provider_network_used":
                False,
            "authority":
                self.authority(),
        }

    def promotion_readiness(
        self,
        candidate_id,
    ):
        candidate = (
            self.store
            .get_candidate(
                candidate_id
            )
        )

        if not candidate:
            raise ValueError(
                "LEAD_CANDIDATE_NOT_FOUND"
            )

        approved = (
            candidate["state"]
            == "APPROVED_FOR_FUTURE_PROMOTION"
        )

        return {
            "candidate_id":
                candidate["candidate_id"],
            "state":
                candidate["state"],
            "approved_for_future_promotion":
                approved,
            "operational_crm_core_present":
                False,
            "promotion_executable":
                False,
            "crm_lead_created":
                False,
            "attribution_write_allowed":
                False,
            "lead_quality_evaluation_allowed":
                False,
            "authority":
                self.authority(),
        }
