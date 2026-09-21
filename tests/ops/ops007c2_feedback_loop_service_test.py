import json

from feedback_loop_service import FeedbackLoopService


class MetricStore:
    def __init__(self):
        self.events = [
            {
                "metric_event_id": "m1",
                "campaign_id": "c1",
                "channel": "FACEBOOK",
                "content_ref": "content-1",
                "metric_type": "views",
                "metric_value": 100,
                "occurred_at": "2026-09-21T00:00:00+00:00",
                "source_type": "REAL",
                "source_ref": "live:s1",
                "quality": "VALID",
                "confidence": 1.0,
                "idempotency_key": "k1",
            },
            {
                "metric_event_id": "m2",
                "campaign_id": "c1",
                "channel": "FACEBOOK",
                "content_ref": "content-1",
                "metric_type": "clicks",
                "metric_value": 20,
                "occurred_at": "2026-09-21T00:00:00+00:00",
                "source_type": "REAL",
                "source_ref": "live:s1",
                "quality": "VALID",
                "confidence": 1.0,
                "idempotency_key": "k2",
            },
        ]
        self.audit = []

    def list_metric_events(self, campaign_id=None, **kwargs):
        return list(self.events)

    def list_audit(self, campaign_id):
        return list(self.audit)

    def append_audit(
        self,
        campaign_id,
        event_type,
        payload=None,
    ):
        self.audit.append(
            {
                "campaign_id": str(campaign_id),
                "event_type": event_type,
                "payload_json": json.dumps(
                    payload or {},
                    sort_keys=True,
                ),
            }
        )


class Intelligence:
    def __init__(self):
        self.calls = 0

    def reaggregate(self, campaign_id):
        self.calls += 1
        return {
            "campaign_id": str(campaign_id),
            "source_type": "REAL",
        }


class Performance:
    def __init__(self):
        self.calls = 0

    def analyze_campaign(self, campaign_id):
        self.calls += 1
        return {
            "campaign_id": str(campaign_id),
            "performance_mode": "REAL",
            "snapshot": {
                "campaign_id": str(campaign_id),
                "goal_type": "TRAFFIC",
                "source_type": "REAL",
            },
        }

    def get_campaign_performance(self, campaign_id):
        return {
            "campaign_id": str(campaign_id),
            "performance_mode": "REAL",
            "snapshot": {
                "source_type": "REAL",
            },
        }


class Learning:
    def __init__(self):
        self.calls = 0
        self.rows = []

    def evaluate_content(self, payload):
        self.calls += 1
        self.rows.append(payload)
        return {
            "content_id": payload["content_id"],
            "status": "ELIGIBLE",
        }

    def handoff(self):
        return {
            "content_patterns": [],
            "ranked_content_intelligence": list(self.rows),
            "publishing_authority": False,
            "optimization_authority": False,
        }


class Recommendations:
    def __init__(self):
        self.calls = 0

    def analyze_campaign_recommendations(self, campaign_id):
        self.calls += 1
        return {
            "campaign_id": str(campaign_id),
            "performance_mode": "REAL",
            "items": [
                {
                    "recommendation_id": "r1",
                    "status": "READY_FOR_REVIEW",
                }
            ],
            "optimization": "NO AUTOMATIC OPTIMIZATION",
        }

    def get_campaign_recommendations(self, campaign_id):
        return {
            "campaign_id": str(campaign_id),
            "performance_mode": "REAL",
            "items": [],
        }


def build_service():
    metric = MetricStore()
    intelligence = Intelligence()
    performance = Performance()
    learning = Learning()
    recommendations = Recommendations()
    service = FeedbackLoopService(
        metric_store=metric,
        intelligence_service=intelligence,
        performance_service=performance,
        learning_service=learning,
        recommendation_service=recommendations,
    )
    return (
        service,
        metric,
        intelligence,
        performance,
        learning,
        recommendations,
    )


if __name__ == "__main__":
    (
        service,
        metric,
        intelligence,
        performance,
        learning,
        recommendations,
    ) = build_service()

    result = service.run("c1")

    assert result["result"] == "PASS"
    assert result["source_type"] == "REAL"
    assert intelligence.calls == 1
    assert performance.calls == 1
    assert learning.calls == 1
    assert recommendations.calls == 1
    assert result["optimization_proposal_created"] is False
    assert result["optimization_execution_triggered"] is False
    assert result["publishing_triggered"] is False
    assert result["budget_mutated"] is False
    assert result["provider_network_used"] is False
    assert (
        result["authority"]["optimization_proposal_authority"]
        is False
    )

    print("OPS007C2_REAL_INPUT_ORCHESTRATION_PASS = True")
    print("OPS007C2_CONTENT_LEARNING_HANDOFF_PASS = True")
    print("OPS007C2_ADVISORY_RECOMMENDATION_PASS = True")
    print("OPS007C2_STOP_BEFORE_OPTIMIZATION_PASS = True")
    print("OPS007C2_SERVICE_TEST = PASS")
