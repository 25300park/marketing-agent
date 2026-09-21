from feedback_loop_service import FeedbackLoopService


class Metric:
    def list_metric_events(self, campaign_id=None, **kwargs):
        return []

    def list_audit(self, campaign_id):
        return []

    def append_audit(self, *args, **kwargs):
        raise AssertionError("NO_AUDIT_WRITE_EXPECTED")


class MustNotCall:
    def __getattr__(self, name):
        raise AssertionError("DOWNSTREAM_MUST_NOT_RUN")


service = FeedbackLoopService(
    metric_store=Metric(),
    intelligence_service=MustNotCall(),
    performance_service=MustNotCall(),
    learning_service=None,
    recommendation_service=MustNotCall(),
)

result = service.run("c1")

assert result["result"] == "BLOCKED"
assert result["reason"] == "NO_METRIC_EVENTS"
assert (
    result["authority"]["optimization_execution_authority"]
    is False
)

print("OPS007C2_NO_METRIC_BLOCK_PASS = True")
print("OPS007C2_NO_DOWNSTREAM_ON_EMPTY_INPUT_PASS = True")
print("OPS007C2_INSUFFICIENT_INPUT_TEST = PASS")
