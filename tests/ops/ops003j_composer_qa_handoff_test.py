import hashlib
import json

from composer_review_handoff_service import (
    ComposerReviewHandoffService,
)


class FakeStore:
    def __init__(self):
        snapshot = {
            "schema_version":
                "OPS003_COMPOSER_SNAPSHOT_V1",
            "content_id":
                "CONTENT-OPS003J",
            "base_version": 1,
            "saved_version": 2,
            "master_content": {
                "body": "Current body"
            },
            "channels": {
                "FACEBOOK": {
                    "message": "FB"
                }
            },
        }

        canonical = json.dumps(
            snapshot,
            ensure_ascii=False,
            sort_keys=True,
            separators=(",", ":"),
        )

        snapshot_hash = hashlib.sha256(
            canonical.encode("utf-8")
        ).hexdigest()

        self.workflow = {
            "content_id":
                "CONTENT-OPS003J",
            "campaign_id":
                "CMP-OPS003J",
            "workflow_status":
                "DRAFT",
            "current_version": 2,
            "metadata": {
                "composer_snapshot":
                    snapshot,
                "composer_snapshot_hash":
                    snapshot_hash,
            },
        }

        self.content = {
            "content_id":
                "CONTENT-OPS003J",
            "content_version": 2,
            "content_body":
                "Current body",
            "content_hash":
                "hash-v2",
        }

    def get_content_workflow(
        self,
        content_id,
    ):
        if content_id != self.workflow["content_id"]:
            return None
        return dict(self.workflow)

    def get_content_object(
        self,
        content_id,
        version=None,
    ):
        if (
            content_id
            != self.content["content_id"]
        ):
            return None
        if (
            version is not None
            and int(version)
            != int(
                self.content[
                    "content_version"
                ]
            )
        ):
            return None
        return dict(self.content)

    def update_content_workflow(
        self,
        content_id,
        *,
        workflow_status=None,
        **_,
    ):
        if (
            content_id
            != self.workflow["content_id"]
        ):
            raise ValueError(
                "CONTENT_WORKFLOW_NOT_FOUND"
            )
        if workflow_status is not None:
            self.workflow[
                "workflow_status"
            ] = workflow_status
        return dict(self.workflow)


class FakeQaService:
    def __init__(self):
        self.reviews = []
        self.fail_create = False

    @staticmethod
    def _canonical_json(value):
        return json.dumps(
            value,
            ensure_ascii=False,
            sort_keys=True,
            separators=(",", ":"),
        )

    @classmethod
    def _composer_snapshot_binding(
        cls,
        workflow,
    ):
        metadata = workflow.get("metadata") or {}
        snapshot = metadata.get(
            "composer_snapshot"
        )
        declared = metadata.get(
            "composer_snapshot_hash"
        ) or ""

        if snapshot is None:
            return {
                "present": False,
                "snapshot": None,
                "hash": "",
            }

        actual = hashlib.sha256(
            cls._canonical_json(
                snapshot
            ).encode("utf-8")
        ).hexdigest()

        if declared and declared != actual:
            raise ValueError(
                "COMPOSER_SNAPSHOT_HASH_MISMATCH"
            )

        return {
            "present": True,
            "snapshot": snapshot,
            "hash": actual,
        }

    def list_reviews(
        self,
        content_id,
        content_version=None,
    ):
        return [
            item
            for item in self.reviews
            if item["content_id"]
            == content_id
            and (
                content_version is None
                or int(
                    item[
                        "content_version"
                    ]
                )
                == int(content_version)
            )
        ]

    def create_review(
        self,
        content_id,
        payload=None,
    ):
        if self.fail_create:
            raise ValueError(
                "QA_EVIDENCE_NOT_READY"
            )

        payload = dict(payload or {})

        review = {
            "review_id":
                payload["review_id"],
            "content_id":
                content_id,
            "content_version":
                int(
                    payload[
                        "content_version"
                    ]
                ),
            "status":
                "PENDING",
            "reviewer_agent_id":
                "09",
        }
        self.reviews.append(review)
        return review


store = FakeStore()
qa = FakeQaService()

service = ComposerReviewHandoffService(
    store,
    qa_service=qa,
)

result = service.handoff(
    "CONTENT-OPS003J",
    base_version=2,
)

assert (
    store.workflow["workflow_status"]
    == "REVIEW_READY"
)
assert (
    result["workflow_status"]
    == "REVIEW_READY"
)
assert result["qa_review"]["status"] == "PENDING"
assert result["governance"] == {
    "qa_review_created": True,
    "qa_review_existing": False,
    "qa_executed": False,
    "ceo_approval_created": False,
    "publisher_job_created": False,
    "provider_write_requested": False,
    "publisher_execution_requested": False,
}

again = service.handoff(
    "CONTENT-OPS003J",
    base_version=2,
)

assert again["idempotent"] is True
assert len(qa.reviews) == 1

try:
    service.handoff(
        "CONTENT-OPS003J",
        base_version=1,
    )
except ValueError as exc:
    assert str(exc).startswith(
        "STALE_CONTENT_BASE_VERSION"
    )
else:
    raise AssertionError(
        "STALE_HANDOFF_NOT_BLOCKED"
    )

rollback_store = FakeStore()
rollback_qa = FakeQaService()
rollback_qa.fail_create = True

rollback_service = (
    ComposerReviewHandoffService(
        rollback_store,
        qa_service=rollback_qa,
    )
)

try:
    rollback_service.handoff(
        "CONTENT-OPS003J",
        base_version=2,
    )
except ValueError as exc:
    assert str(exc) == "QA_EVIDENCE_NOT_READY"
else:
    raise AssertionError(
        "QA_FAILURE_NOT_PROPAGATED"
    )

assert (
    rollback_store.workflow[
        "workflow_status"
    ]
    == "DRAFT"
)

print("OPS003J_DRAFT_TO_REVIEW_READY_PASS = True")
print("OPS003J_QA_REVIEW_CREATE_PASS = True")
print("OPS003J_IDEMPOTENT_REVIEW_PASS = True")
print("OPS003J_STALE_VERSION_BLOCK_PASS = True")
print("OPS003J_COMPENSATING_ROLLBACK_PASS = True")
print("OPS003J_QA_EXECUTED = False")
print("OPS003J_AUTO_CEO = False")
print("OPS003J_AUTO_PUBLISHER_JOB = False")
print("OPS003J_PROVIDER_WRITE = False")
print("OPS003J_QA_HANDOFF_TEST = PASS")
