from marketing_metric_aggregator import MarketingMetricAggregator

class Store:
    def __init__(self, events):
        self.events = events
        self.saved = []

    def list_metric_events(self, campaign_id=None, **kwargs):
        return list(self.events)

    def save_metric_snapshot(self, snapshot):
        self.saved.append(dict(snapshot))
        return snapshot

def event(source_type, value=1):
    return {
        "campaign_id": "c1",
        "channel": "FACEBOOK",
        "content_ref": "content-1",
        "metric_type": "clicks",
        "metric_value": value,
        "occurred_at": "2026-09-21T00:00:00+00:00",
        "source_type": source_type,
    }

simulated = Store([event("SIMULATED")])
out = MarketingMetricAggregator(simulated).aggregate_campaign(
    "c1",
    calculated_at="2026-09-21T00:00:00+00:00",
)
assert out["source_type"] == "SIMULATED"
assert out["source_types"] == ["SIMULATED"]
assert out["mixed_source"] is False

live = Store([event("REAL"), event("REAL", 2)])
out = MarketingMetricAggregator(live).aggregate_campaign(
    "c1",
    calculated_at="2026-09-21T00:00:00+00:00",
)
assert out["source_type"] == "REAL"
assert out["source_types"] == ["REAL"]
assert all(
    x["source_type"] == "REAL"
    for x in live.saved
)

mixed = Store([
    event("SIMULATED"),
    event("REAL", 2),
    event("IMPORTED", 3),
])
out = MarketingMetricAggregator(mixed).aggregate_campaign(
    "c1",
    calculated_at="2026-09-21T00:00:00+00:00",
)
assert out["source_type"] == "REAL"
assert out["source_types"] == [
    "IMPORTED",
    "REAL",
    "SIMULATED",
]
assert out["mixed_source"] is True

print("OPS007C1_AGGREGATOR_SIMULATED_COMPAT_PASS = True")
print("OPS007C1_AGGREGATOR_REAL_PROVENANCE_PASS = True")
print("OPS007C1_AGGREGATOR_MIXED_PROVENANCE_PASS = True")
print("OPS007C1_AGGREGATOR_TEST = PASS")
