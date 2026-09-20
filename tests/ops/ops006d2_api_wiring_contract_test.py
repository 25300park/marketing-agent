from pathlib import Path

source = Path(
    "live_outcome_api.py"
).read_text(
    encoding="utf-8",
)

service_source = Path(
    "live_outcome_service.py"
).read_text(
    encoding="utf-8",
)

store_source = Path(
    "live_outcome_store.py"
).read_text(
    encoding="utf-8",
)

required_api = [
    "LiveOutcomeMetricHandoffService",
    "MarketingMetricStore",
    "metric_store=MarketingMetricStore(memory_store)",
    "metric_handoff=LiveOutcomeMetricHandoffService(metric_store)",
    "metric_handoff=metric_handoff",
]

for token in required_api:
    assert token in source, token

assert (
    "metric_handoff=None"
    in service_source
)

assert (
    "_handoff_snapshot"
    in service_source
)

assert (
    "snapshot_by_fingerprint"
    in store_source
)

for forbidden in [
    "requests.",
    "httpx.",
    "graph.facebook.com",
    "youtube.googleapis.com",
    "business-api.tiktok.com",
]:
    assert forbidden not in (
        source
        + service_source
    ).lower()

print(
    "OPS006D2_API_METRIC_STORE_WIRING_PASS = True"
)
print(
    "OPS006D2_SERVICE_OPTIONAL_HANDOFF_PASS = True"
)
print(
    "OPS006D2_DUPLICATE_RECOVERY_LOOKUP_PASS = True"
)
print(
    "OPS006D2_NO_PROVIDER_NETWORK_WIRING_PASS = True"
)
print(
    "OPS006D2_API_WIRING_CONTRACT_TEST = PASS"
)
