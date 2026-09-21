from tests.ops.ops007c2_feedback_loop_service_test import (
    build_service,
)

(
    service,
    metric,
    intelligence,
    performance,
    learning,
    recommendations,
) = build_service()

first = service.run("c1")

calls_after_first = (
    intelligence.calls,
    performance.calls,
    learning.calls,
    recommendations.calls,
)

second = service.run("c1")

assert first["result"] == "PASS"
assert second["result"] == "DUPLICATE"
assert second["writes_performed"] is False

assert (
    intelligence.calls,
    performance.calls,
    learning.calls,
    recommendations.calls,
) == calls_after_first

completed = [
    row
    for row in metric.audit
    if row.get("event_type")
    == "OPS007_FEEDBACK_LOOP_COMPLETED"
]

assert len(completed) == 1

print("OPS007C2_INPUT_FINGERPRINT_PASS = True")
print("OPS007C2_DUPLICATE_NO_REWRITE_PASS = True")
print("OPS007C2_COMPLETION_AUDIT_IDEMPOTENCY_PASS = True")
print("OPS007C2_IDEMPOTENCY_TEST = PASS")
