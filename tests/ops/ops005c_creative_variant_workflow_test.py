from creative_variant_service import (
    CreativeVariantWorkflowService,
)


class FakeStore:
    def __init__(self):
        self.workflow = {
            "content_id": "CONTENT-OPS005C",
            "title": "Workflow title",
            "current_version": 4,
            "metadata_json": {
                "composer_snapshot": {
                    "saved_version": 4,
                    "master_content": {
                        "title": "Composer title",
                        "body": "Old composer body",
                        "cta": "Contact",
                        "url": "https://rbs-homes.com/",
                        "hashtags": ["BGC"],
                    },
                },
                "repurposing": {
                    "contract_version":
                        "OPS004_REPURPOSING_CONTRACT_V1",
                    "mode": "SUMMARY",
                    "repurpose_hash": "rep-hash",
                    "source_binding": {
                        "content_id": "CONTENT-OPS005C",
                        "source_content_version": 3,
                        "source_content_hash": "hash-v3",
                    },
                },
            },
        }

        self.content = {
            "content_id": "CONTENT-OPS005C",
            "content_version": 4,
            "content_body":
                "Canonical current body. Second fact.",
            "content_hash": "content-hash-v4",
        }

    def get_content_workflow(self, content_id):
        if content_id != self.workflow["content_id"]:
            return None
        return dict(self.workflow)

    def get_content_object(self, content_id, version=None):
        if content_id != self.content["content_id"]:
            return None
        if (
            version is not None
            and int(version)
            != int(self.content["content_version"])
        ):
            return None
        return dict(self.content)


service = CreativeVariantWorkflowService(
    FakeStore()
)

result = service.preview(
    "CONTENT-OPS005C",
    dimension="CTA",
    variant_count=3,
    source_content_version=4,
)

assert (
    result["source_binding"]["source_content_version"]
    == 4
)
assert (
    result["source_binding"]["source_content_hash"]
    == "content-hash-v4"
)
assert (
    result["variants"][0]["master_content"]["title"]
    == "Composer title"
)
assert (
    result["variants"][0]["master_content"]["body"]
    == "Canonical current body. Second fact."
)
assert result["preview_only"] is True
assert result["persistence_write"] is False
assert (
    result["repurposing_provenance"]["mode"]
    == "SUMMARY"
)

try:
    service.preview(
        "CONTENT-OPS005C",
        dimension="HEADLINE",
        variant_count=3,
        source_content_version=3,
    )
except ValueError as exc:
    assert str(exc).startswith(
        "STALE_CREATIVE_VARIANT_SOURCE_VERSION"
    )
else:
    raise AssertionError(
        "STALE_SOURCE_NOT_BLOCKED"
    )

print("OPS005C_CURRENT_VERSION_BINDING_PASS = True")
print("OPS005C_COMPOSER_MASTER_REUSE_PASS = True")
print("OPS005C_CANONICAL_BODY_AUTHORITY_PASS = True")
print("OPS005C_REPURPOSING_PROVENANCE_REUSE_PASS = True")
print("OPS005C_STALE_SOURCE_BLOCK_PASS = True")
print("OPS005C_PERSISTENCE_WRITE = False")
print("OPS005C_WORKFLOW_TEST = PASS")
