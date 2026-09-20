from flask import Flask
from channel_content_adapter_api import register_channel_content_adapter_routes

app = Flask(__name__)
register_channel_content_adapter_routes(app)
client = app.test_client()

master = {
    "content_id": "CNT-OPS002B-001",
    "version": "v1",
    "title": "BGC Condo Market Update",
    "body": "A concise BGC market update for renters and investors.",
    "cta": "Message MRHOMES for details.",
    "url": "https://rbs-homes.com/",
    "hashtags": ["BGC", "RealEstate"],
}

r = client.get("/api/channel-content/channels")
assert r.status_code == 200
j = r.get_json()
assert j["ok"] is True
assert len(j["channels"]) == 6
assert j["publication_authority"] is False
assert j["provider_write_allowed"] is False

r = client.post(
    "/api/channel-content/adapt",
    json={"channel": "FACEBOOK", "master_content": master},
)
assert r.status_code == 200
j = r.get_json()
assert j["ok"] is True
assert j["content"]["channel"] == "FACEBOOK"
assert j["handoff"]["state"] == "READY_FOR_GOVERNED_REVIEW"
assert j["handoff"]["requires_qa"] is True
assert j["handoff"]["requires_ceo_approval"] is True
assert j["handoff"]["publisher_gate_required"] is True
assert j["handoff"]["publisher_execution_requested"] is False
assert j["handoff"]["provider_write_requested"] is False

r = client.post(
    "/api/channel-content/adapt-all",
    json={"master_content": master},
)
assert r.status_code == 200
j = r.get_json()
assert j["ok"] is True
assert j["count"] == 6
assert set(j["contents"].keys()) == {
    "FACEBOOK",
    "INSTAGRAM",
    "TIKTOK",
    "YOUTUBE",
    "THREADS",
    "X",
}
assert j["handoff"]["publisher_execution_requested"] is False
assert j["handoff"]["provider_write_requested"] is False

r = client.post(
    "/api/channel-content/adapt",
    json={"channel": "UNKNOWN", "master_content": master},
)
assert r.status_code == 400
j = r.get_json()
assert j["ok"] is False
assert j["error"] == "UNSUPPORTED_CHANNEL"

print("OPS002B_ROUTE_CHANNELS_PASS = True")
print("OPS002B_SINGLE_ADAPT_PASS = True")
print("OPS002B_ADAPT_ALL_PASS = True")
print("OPS002B_GOVERNED_HANDOFF_PASS = True")
print("OPS002B_PROVIDER_WRITE = False")
print("OPS002B_API_TEST = PASS")
