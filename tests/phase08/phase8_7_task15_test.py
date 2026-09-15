from executive_learning_snapshot import *
p={"learning_id":"l1","created_at":"2026-08-23"};a=build_learning_snapshot(p);b=build_learning_snapshot({**p,"created_at":"2026-08-24"})
assert a["snapshot_id"]==b["snapshot_id"];s=LearningSnapshotStore();s.save(a);s.save(a);assert len(s.list())==1
print("EI_8715_SNAPSHOT_GATE_PASS = True")