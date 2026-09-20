from channel_content_workflow_bridge_service import ChannelContentWorkflowBridgeService


class FakeStore:
    def __init__(self):
        self.workflow = {
            "content_id": "CNT-OPS002E-001",
            "campaign_id": "CMP-OPS002E-001",
            "title": "BGC Rental Update",
            "channel": "FACEBOOK",
            "current_version": 2,
            "workflow_status": "REVIEW_READY",
            "metadata": {
                "call_to_action": "Message MRHOMES.",
                "url": "https://rbs-homes.com/",
                "hashtags": ["BGC", "Condo"],
            },
        }
        self.content = {
            "content_id": "CNT-OPS002E-001",
            "content_version": 2,
            "content_body": "Canonical Agent 06 copy output.",
            "content_hash": "hash-ops002e",
        }

    def get_content_workflow(self, content_id):
        if content_id == self.workflow["content_id"]:
            return dict(self.workflow)
        return None

    def get_content_object(self, content_id):
        if content_id == self.content["content_id"]:
            return dict(self.content)
        return None


bridge = ChannelContentWorkflowBridgeService(FakeStore())
items = bridge.adapt_all("CNT-OPS002E-001")

for channel, item in items.items():
    governance = item["governance"]

    assert governance["requires_qa"] is True
    assert governance["requires_ceo_approval"] is True
    assert governance["publisher_gate_required"] is True

    assert governance["publication_authority"] is False
    assert governance["provider_write_allowed"] is False
    assert governance["provider_activation_allowed"] is False

    assert governance["workflow_mutated"] is False
    assert governance["approval_mutated"] is False
    assert governance["publisher_job_created"] is False

    # Derived content must never forge authority artifacts.
    forbidden_keys = {
        "qa_review_id",
        "ceo_approval_id",
        "approval_id",
        "publisher_job_id",
        "publish_authorization_id",
        "provider_object_id",
        "provider_post_id",
    }

    flattened_keys = set(item.keys()) | set(item.get("payload", {}).keys()) | set(governance.keys())
    assert not (flattened_keys & forbidden_keys), (
        channel,
        flattened_keys & forbidden_keys,
    )

print("OPS002E_QA_GATE_REQUIRED = True")
print("OPS002E_CEO_GATE_REQUIRED = True")
print("OPS002E_PUBLISHER_GATE_REQUIRED = True")
print("OPS002E_NO_FORGED_AUTHORITY_ARTIFACTS = True")
print("OPS002E_WORKFLOW_MUTATION = False")
print("OPS002E_APPROVAL_MUTATION = False")
print("OPS002E_PUBLISHER_JOB_CREATED = False")
print("OPS002E_PROVIDER_WRITE = False")
print("OPS002E_GOVERNANCE_CONTRACT_TEST = PASS")
