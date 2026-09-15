from executive_advisory_snapshot import *
p={"request_id":"r1","created_at":"2026-08-23"};a=build_advisory_snapshot(p);b=build_advisory_snapshot({**p,"created_at":"2026-08-24"})
assert a["snapshot_id"]==b["snapshot_id"];s=AdvisorySnapshotStore();s.save(a);s.save(a);assert len(s.list())==1
print("EI_81315_SNAPSHOT_GATE_PASS = True")