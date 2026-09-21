from campaign_performance_service import CampaignPerformanceService

class MetricStore:
    def __init__(self, events):
        self.events = events

    def list_metric_events(self, campaign_id=None, **kwargs):
        return list(self.events)

class PerformanceStore:
    def __init__(self, snapshot):
        self.snapshot = snapshot

    def latest_snapshot(self, campaign_id):
        return dict(self.snapshot) if self.snapshot else None

    def get_state(self, campaign_id):
        return {
            "campaign_id": str(campaign_id),
            "state": "AVAILABLE",
        }

    def list_comparisons(self, campaign_id):
        return []

    def list_snapshots(self):
        return [dict(self.snapshot)] if self.snapshot else []

class Base:
    pass

sim = CampaignPerformanceService(
    Base(),
    MetricStore([{"source_type": "SIMULATED"}]),
    PerformanceStore({
        "campaign_id": "c1",
        "source_type": "SIMULATED",
        "classification": "ON_TRACK",
    }),
)

assert sim._metric_source_type("c1") == "SIMULATED"
assert (
    sim.get_campaign_performance("c1")["performance_mode"]
    == "SIMULATED"
)

live = CampaignPerformanceService(
    Base(),
    MetricStore([
        {"source_type": "REAL"},
        {"source_type": "IMPORTED"},
    ]),
    PerformanceStore({
        "campaign_id": "c1",
        "source_type": "REAL",
        "classification": "ON_TRACK",
    }),
)

assert live._metric_source_type("c1") == "REAL"

perf = live.get_campaign_performance("c1")

assert perf["performance_mode"] == "REAL"
assert (
    perf["disclaimer"]
    == "SOURCE-BOUND MARKETING PERFORMANCE"
)
assert (
    live.get_campaign_trend("c1")["performance_mode"]
    == "REAL"
)
assert (
    live.get_campaign_comparison("c1")["baseline_label"]
    == "SOURCE-BOUND INTERNAL BASELINE"
)

print("OPS007C1_PERFORMANCE_SIMULATED_COMPAT_PASS = True")
print("OPS007C1_PERFORMANCE_REAL_MODE_PASS = True")
print("OPS007C1_PERFORMANCE_SOURCE_BOUND_DISCLAIMER_PASS = True")
print("OPS007C1_PERFORMANCE_TEST = PASS")
