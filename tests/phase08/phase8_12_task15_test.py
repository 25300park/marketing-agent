from executive_decision_support_snapshot import *
p={"query_id":"q1","created_at":"2026-08-23"};a=build_decision_support_snapshot(p);b=build_decision_support_snapshot({**p,"created_at":"2026-08-24"})
assert a["snapshot_id"]==b["snapshot_id"];s=DecisionSupportSnapshotStore();s.save(a);s.save(a);assert len(s.list())==1
print("EI_81215_SNAPSHOT_GATE_PASS = True")