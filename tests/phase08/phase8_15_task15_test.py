from executive_decision_record_snapshot import *
p={"decision_id":"d1","created_at":"2026-08-23"};a=build_decision_record_snapshot(p);b=build_decision_record_snapshot({**p,"created_at":"2026-08-24"})
assert a["snapshot_id"]==b["snapshot_id"];s=DecisionRecordSnapshotStore();s.save(a);s.save(a);assert len(s.list())==1
print("EI_81515_SNAPSHOT_GATE_PASS = True")