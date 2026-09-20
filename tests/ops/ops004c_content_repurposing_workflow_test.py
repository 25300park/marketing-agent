from content_repurposing_service import (
    ContentRepurposingWorkflowService,
)


class FakeStore:
    def __init__(self):
        self.workflow = {
            "content_id":
                "CONTENT-OPS004C",
            "title":
                "Canonical title",
            "current_version":
                4,
            "metadata": {
                "composer_snapshot": {
                    "saved_version":
                        4,
                    "master_content": {
                        "title":
                            "Composer title",
                        "body":
                            "Old composer body",
                        "cta":
                            "Contact us",
                        "url":
                            "https://rbs-homes.com/",
                        "hashtags":
                            ["BGC"],
                    },
                },
            },
        }

        self.content = {
            "content_id":
                "CONTENT-OPS004C",
            "content_version":
                4,
            "content_body":
                "Canonical current body. Second fact.",
            "content_hash":
                "content-hash-v4",
        }

    def get_content_workflow(
        self,
        content_id,
    ):
        if (
            content_id
            != self.workflow[
                "content_id"
            ]
        ):
            return None

        return dict(
            self.workflow
        )

    def get_content_object(
        self,
        content_id,
        version=None,
    ):
        if (
            content_id
            != self.content[
                "content_id"
            ]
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

        return dict(
            self.content
        )


store = FakeStore()

service = (
    ContentRepurposingWorkflowService(
        store
    )
)

result = service.preview(
    "CONTENT-OPS004C",
    mode="SOCIAL_CAPTION",
    source_content_version=4,
)

assert (
    result[
        "source_binding"
    ][
        "source_content_version"
    ]
    == 4
)

assert (
    result[
        "source_binding"
    ][
        "source_content_hash"
    ]
    == "content-hash-v4"
)

assert (
    result["title"]
    == "Composer title"
)

assert (
    result["body"]
    == "Canonical current body. Second fact."
)

assert (
    result["preview_only"]
    is True
)

assert (
    result[
        "persistence_write"
    ]
    is False
)

try:
    service.preview(
        "CONTENT-OPS004C",
        mode="SUMMARY",
        source_content_version=3,
    )
except ValueError as exc:
    assert str(exc).startswith(
        "STALE_REPURPOSING_SOURCE_VERSION"
    )
else:
    raise AssertionError(
        "STALE_SOURCE_NOT_BLOCKED"
    )

print(
    "OPS004C_CURRENT_VERSION_BINDING_PASS = True"
)
print(
    "OPS004C_COMPOSER_MASTER_REUSE_PASS = True"
)
print(
    "OPS004C_CANONICAL_BODY_AUTHORITY_PASS = True"
)
print(
    "OPS004C_STALE_SOURCE_BLOCK_PASS = True"
)
print(
    "OPS004C_PERSISTENCE_WRITE = False"
)
print(
    "OPS004C_WORKFLOW_TEST = PASS"
)
