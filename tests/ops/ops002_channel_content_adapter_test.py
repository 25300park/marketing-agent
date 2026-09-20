import copy
import json

from channel_content_adapter_service import (
    CHANNEL_CONTENT_ADAPTER_VERSION,
    ChannelContentAdapterService,
    SUPPORTED_CHANNELS,
)


def require(condition, message):
    if not condition:
        raise AssertionError(message)


master = {
    "content_id": "CNT-OPS002-001",
    "version": "v3",
    "title": "BGC 2BR Condo for Rent",
    "body": "Modern two-bedroom residence in BGC with convenient access to offices and retail.",
    "cta": "Message MRHOMES for viewing availability.",
    "url": "https://rbs-homes.com/property/example",
    "hashtags": ["#BGC", "condo", "BGC", "Metro Manila"],
    "assets": ["image-01.jpg"],
}

before = copy.deepcopy(master)
service = ChannelContentAdapterService()
all_payloads = service.adapt_all(master)

require(master == before, "MASTER_CONTENT_MUTATED")
require(
    set(all_payloads.keys()) == set(SUPPORTED_CHANNELS),
    "SUPPORTED_CHANNEL_SET_MISMATCH",
)

source_hashes = {item["source_hash"] for item in all_payloads.values()}
require(len(source_hashes) == 1, "SOURCE_HASH_DRIFT")

for channel, item in all_payloads.items():
    require(item["adapter_version"] == CHANNEL_CONTENT_ADAPTER_VERSION, "VERSION_MISMATCH")
    require(item["channel"] == channel, "CHANNEL_BINDING_MISMATCH")
    require(item["source_content_id"] == "CNT-OPS002-001", "CONTENT_ID_BINDING_MISMATCH")
    require(item["source_version"] == "v3", "CONTENT_VERSION_BINDING_MISMATCH")
    require(item["derived_hash"], "DERIVED_HASH_MISSING")
    require(item["governance"]["requires_qa"] is True, "QA_GATE_NOT_REQUIRED")
    require(item["governance"]["requires_ceo_approval"] is True, "CEO_GATE_NOT_REQUIRED")
    require(item["governance"]["publisher_gate_required"] is True, "PUBLISHER_GATE_NOT_REQUIRED")
    require(item["governance"]["publication_authority"] is False, "ILLEGAL_PUBLICATION_AUTHORITY")
    require(item["governance"]["provider_write_allowed"] is False, "ILLEGAL_PROVIDER_WRITE")
    require(item["governance"]["provider_activation_allowed"] is False, "ILLEGAL_PROVIDER_ACTIVATION")

require(
    all_payloads["FACEBOOK"]["payload"]["hashtags"] == ["#BGC", "#condo", "#MetroManila"],
    "HASHTAG_NORMALIZATION_FAILED",
)
require(
    len(all_payloads["X"]["payload"]["text"]) <= 280,
    "X_INTERNAL_POLICY_LIMIT_FAILED",
)
require(
    len(all_payloads["YOUTUBE"]["payload"]["title"]) <= 100,
    "YOUTUBE_INTERNAL_TITLE_POLICY_FAILED",
)

again = service.adapt_all(master)
require(
    json.dumps(all_payloads, ensure_ascii=False, sort_keys=True)
    == json.dumps(again, ensure_ascii=False, sort_keys=True),
    "NON_DETERMINISTIC_OUTPUT",
)

try:
    service.adapt(master, "UNKNOWN")
except ValueError as exc:
    require(str(exc) == "UNSUPPORTED_CHANNEL", "WRONG_UNSUPPORTED_CHANNEL_ERROR")
else:
    raise AssertionError("UNSUPPORTED_CHANNEL_NOT_BLOCKED")

print("OPS002_CHANNEL_COUNT =", len(all_payloads))
print("OPS002_SUPPORTED_CHANNELS =", ",".join(SUPPORTED_CHANNELS))
print("OPS002_MASTER_CONTENT_IMMUTABLE = True")
print("OPS002_SOURCE_BINDING_HASH_STABLE = True")
print("OPS002_HASHTAG_NORMALIZATION_PASS = True")
print("OPS002_POLICY_LIMITS_PASS = True")
print("OPS002_GOVERNANCE_PRESERVED = True")
print("OPS002_PROVIDER_WRITE = False")
print("OPS002_CORE_TEST = PASS")
