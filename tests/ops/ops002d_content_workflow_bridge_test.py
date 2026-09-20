from flask import Flask

from channel_content_adapter_api import register_channel_content_adapter_routes
from channel_content_workflow_bridge_service import (
    ChannelContentWorkflowBridgeService,
)


class FakeStore:
    def __init__(self):
        self.workflow = {
            "content_id": "CNT-002D-001",
            "campaign_id": "CMP-001",
            "title": "BGC Condo Market Update",
            "channel": "FACEBOOK",
            "current_version": 3,
            "workflow_status": "REVIEW_READY",
            "metadata": {
                "call_to_action": "Message MRHOMES for details.",
                "url": "https://rbs-homes.com/",
                "hashtags": ["BGC", "RealEstate"],
                "assets": ["image-01.jpg"],
            },
        }
        self.content = {
            "content_id": "CNT-002D-001",
            "content_version": 3,
            "content_body": "Latest approved draft body from Agent 06.",
            "content_hash": "abc123",
        }

    def get_content_workflow(self, content_id):
        if content_id == self.workflow["content_id"]:
            return dict(self.workflow)
        return None

    def get_content_object(self, content_id):
        if content_id == self.content["content_id"]:
            return dict(self.content)
        return None


store = FakeStore()
bridge = ChannelContentWorkflowBridgeService(store)

master = bridge.build_master_content("CNT-002D-001")
assert master["content_id"] == "CNT-002D-001"
assert master["version"] == "3"
assert master["body"] == "Latest approved draft body from Agent 06."
assert master["source_channel"] == "FACEBOOK"
assert master["content_hash"] == "abc123"

single = bridge.adapt("CNT-002D-001", "INSTAGRAM")
assert single["channel"] == "INSTAGRAM"
assert single["workflow_binding"]["content_version"] == "3"
assert single["governance"]["workflow_mutated"] is False
assert single["governance"]["approval_mutated"] is False
assert single["governance"]["publisher_job_created"] is False
assert single["governance"]["provider_write_allowed"] is False

all_items = bridge.adapt_all("CNT-002D-001")
assert len(all_items) == 6
assert set(all_items.keys()) == {
    "FACEBOOK",
    "INSTAGRAM",
    "TIKTOK",
    "YOUTUBE",
    "THREADS",
    "X",
}

app = Flask(__name__)
register_channel_content_adapter_routes(app, store)
client = app.test_client()

r = client.post(
    "/api/content-workflows/CNT-002D-001/channel-content/adapt",
    json={"channel": "YOUTUBE"},
)
assert r.status_code == 200
j = r.get_json()
assert j["ok"] is True
assert j["content"]["channel"] == "YOUTUBE"
assert j["content"]["workflow_binding"]["content_hash"] == "abc123"
assert j["handoff"]["publisher_execution_requested"] is False
assert j["handoff"]["provider_write_requested"] is False

r = client.post(
    "/api/content-workflows/CNT-002D-001/channel-content/adapt-all",
    json={},
)
assert r.status_code == 200
j = r.get_json()
assert j["count"] == 6
assert j["handoff"]["requires_qa"] is True
assert j["handoff"]["requires_ceo_approval"] is True
assert j["handoff"]["publisher_gate_required"] is True

r = client.post(
    "/api/content-workflows/UNKNOWN/channel-content/adapt",
    json={"channel": "FACEBOOK"},
)
assert r.status_code == 400
assert r.get_json()["error"] == "CONTENT_WORKFLOW_NOT_FOUND"

store.workflow["current_version"] = 2
try:
    bridge.build_master_content("CNT-002D-001")
except ValueError as exc:
    assert str(exc) == "CONTENT_VERSION_BINDING_MISMATCH"
else:
    raise AssertionError("VERSION_MISMATCH_NOT_BLOCKED")

print("OPS002D_MASTER_CONTENT_BINDING_PASS = True")
print("OPS002D_CURRENT_VERSION_BINDING_PASS = True")
print("OPS002D_SINGLE_CHANNEL_BRIDGE_PASS = True")
print("OPS002D_ALL_CHANNEL_BRIDGE_PASS = True")
print("OPS002D_GOVERNANCE_BOUNDARY_PASS = True")
print("OPS002D_PROVIDER_WRITE = False")
print("OPS002D_BRIDGE_TEST = PASS")
