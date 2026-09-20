from qa_production_service import QAProductionService


class ComposerReviewHandoffService:
    def __init__(self, store, qa_service=None):
        self.store = store
        self.qa_service = (
            qa_service
            if qa_service is not None
            else QAProductionService(store)
        )

    @staticmethod
    def _normalize_version(value):
        version = int(value or 0)
        if version < 1:
            raise ValueError(
                "COMPOSER_BASE_VERSION_REQUIRED"
            )
        return version

    def _existing_review(
        self,
        content_id,
        content_version,
    ):
        list_reviews = getattr(
            self.qa_service,
            "list_reviews",
            None,
        )
        if not callable(list_reviews):
            return None

        items = list_reviews(
            content_id,
            content_version,
        ) or []

        return items[-1] if items else None

    def handoff(
        self,
        content_id,
        *,
        base_version,
        reviewer_agent_id="09",
    ):
        content_id = str(content_id or "").strip()
        if not content_id:
            raise ValueError("CONTENT_ID_REQUIRED")

        base_version = self._normalize_version(
            base_version
        )

        workflow = self.store.get_content_workflow(
            content_id
        )
        if workflow is None:
            raise ValueError(
                "CONTENT_WORKFLOW_NOT_FOUND"
            )

        current_version = int(
            workflow.get("current_version", 0)
            or 0
        )

        if current_version != base_version:
            raise ValueError(
                "STALE_CONTENT_BASE_VERSION: "
                f"base={base_version}, "
                f"current={current_version}"
            )

        status = str(
            workflow.get("workflow_status") or ""
        ).strip().upper()

        if status not in {
            "DRAFT",
            "REVIEW_READY",
        }:
            raise ValueError(
                "COMPOSER_QA_HANDOFF_STATUS_INVALID:"
                + status
            )

        content = self.store.get_content_object(
            content_id,
            base_version,
        )
        if content is None:
            raise ValueError(
                "CONTENT_VERSION_NOT_FOUND"
            )

        binding = (
            self.qa_service
            ._composer_snapshot_binding(
                workflow
            )
        )

        if not binding.get("present"):
            raise ValueError(
                "COMPOSER_SNAPSHOT_REQUIRED"
            )

        snapshot = binding.get("snapshot") or {}

        if (
            str(snapshot.get("content_id") or "")
            != content_id
        ):
            raise ValueError(
                "COMPOSER_SNAPSHOT_CONTENT_MISMATCH"
            )

        saved_version = int(
            snapshot.get("saved_version", 0)
            or 0
        )
        if saved_version != base_version:
            raise ValueError(
                "COMPOSER_SNAPSHOT_VERSION_MISMATCH"
            )

        existing = self._existing_review(
            content_id,
            base_version,
        )
        if existing is not None:
            return {
                "content_id": content_id,
                "content_version":
                    base_version,
                "workflow_status":
                    "REVIEW_READY",
                "qa_review": existing,
                "idempotent": True,
                "governance": {
                    "qa_review_created":
                        False,
                    "qa_review_existing":
                        True,
                    "qa_executed": False,
                    "ceo_approval_created":
                        False,
                    "publisher_job_created":
                        False,
                    "provider_write_requested":
                        False,
                    "publisher_execution_requested":
                        False,
                },
            }

        original_status = status
        transitioned = False

        try:
            if status == "DRAFT":
                workflow = (
                    self.store
                    .update_content_workflow(
                        content_id,
                        workflow_status=
                            "REVIEW_READY",
                    )
                )
                transitioned = True

            review_id = (
                f"QA-COMPOSER-"
                f"{content_id}-V{base_version}"
            )

            review = (
                self.qa_service
                .create_review(
                    content_id,
                    {
                        "review_id":
                            review_id,
                        "content_version":
                            base_version,
                        "reviewer_agent_id":
                            str(
                                reviewer_agent_id
                                or "09"
                            ),
                        "reviewer_agent":
                            str(
                                reviewer_agent_id
                                or "09"
                            ),
                        "agent_id":
                            str(
                                reviewer_agent_id
                                or "09"
                            ),
                    },
                )
            )
        except Exception:
            if transitioned:
                try:
                    current = (
                        self.store
                        .get_content_workflow(
                            content_id
                        )
                    )
                    if (
                        current is not None
                        and int(
                            current.get(
                                "current_version",
                                0,
                            )
                            or 0
                        )
                        == base_version
                        and str(
                            current.get(
                                "workflow_status",
                                "",
                            )
                        ).upper()
                        == "REVIEW_READY"
                    ):
                        self.store.update_content_workflow(
                            content_id,
                            workflow_status=
                                original_status,
                        )
                except Exception:
                    pass
            raise

        return {
            "content_id": content_id,
            "content_version": base_version,
            "workflow_status":
                "REVIEW_READY",
            "qa_review": review,
            "idempotent": False,
            "governance": {
                "qa_review_created": True,
                "qa_review_existing": False,
                "qa_executed": False,
                "ceo_approval_created": False,
                "publisher_job_created": False,
                "provider_write_requested":
                    False,
                "publisher_execution_requested":
                    False,
            },
        }
