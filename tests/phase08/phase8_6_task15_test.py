from executive_review_snapshot import *
p={"decision_id":"d1","created_at":"2026-08-23"};a=build_review_snapshot(p);b=build_review_snapshot({**p,"created_at":"2026-08-24"})
assert a["snapshot_id"]==b["snapshot_id"];s=ReviewSnapshotStore();s.save(a);s.save(a);assert len(s.list())==1
print("EI_8615_SNAPSHOT_GATE_PASS = True")