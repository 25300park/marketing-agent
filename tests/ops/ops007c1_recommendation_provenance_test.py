from recommendation_service import RecommendationService

class PerfStore:
    def __init__(self, rows):
        self.rows = rows

    def latest_snapshot(self, cid):
        rows = [
            x
            for x in self.rows
            if str(x.get("campaign_id")) == str(cid)
        ]
        return dict(rows[-1]) if rows else None

    def list_snapshots(self):
        return [dict(x) for x in self.rows]

class RecStore:
    def list_current(self, cid=None):
        return []

    def list_snapshots(self, cid=None):
        return []

    def get_analysis_state(self, cid):
        return {
            "campaign_id": str(cid),
            "state": "AVAILABLE",
        }

class Base:
    def get_campaign(self, cid):
        return {"campaign_id": str(cid)}

sim = RecommendationService(
    Base(),
    RecStore(),
    PerfStore([
        {
            "campaign_id": "c1",
            "source_type": "SIMULATED",
        },
    ]),
)

assert (
    sim.get_campaign_recommendations("c1")[
        "performance_mode"
    ]
    == "SIMULATED"
)

live = RecommendationService(
    Base(),
    RecStore(),
    PerfStore([
        {
            "campaign_id": "c1",
            "source_type": "REAL",
        },
    ]),
)

out = live.get_campaign_recommendations("c1")

assert out["performance_mode"] == "REAL"
assert (
    out["disclaimer"]
    == "SOURCE-BOUND MARKETING RECOMMENDATIONS"
)

mixed = RecommendationService(
    Base(),
    RecStore(),
    PerfStore([
        {
            "campaign_id": "c1",
            "source_type": "SIMULATED",
        },
        {
            "campaign_id": "c2",
            "source_type": "REAL",
        },
    ]),
)

assert (
    mixed.get_recommendation_overview()[
        "performance_mode"
    ]
    == "REAL"
)

print("OPS007C1_RECOMMENDATION_SIMULATED_COMPAT_PASS = True")
print("OPS007C1_RECOMMENDATION_REAL_MODE_PASS = True")
print("OPS007C1_RECOMMENDATION_OVERVIEW_PROVENANCE_PASS = True")
print("OPS007C1_RECOMMENDATION_TEST = PASS")
