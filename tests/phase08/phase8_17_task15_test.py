from executive_decision_review_snapshot import *
p={"review_id":"r1","created_at":"2026-08-23"};a=build_decision_review_snapshot(p);b=build_decision_review_snapshot({**p,"created_at":"2026-08-24"})
assert a["snapshot_id"]==b["snapshot_id"];s=DecisionReviewSnapshotStore();s.save(a);s.save(a);assert len(s.list())==1
print("EI_81715_SNAPSHOT_GATE_PASS = True")