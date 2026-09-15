from executive_decision_outcome_snapshot import *
p={"case_id":"f1","created_at":"2026-08-23"};a=build_decision_outcome_snapshot(p);b=build_decision_outcome_snapshot({**p,"created_at":"2026-08-24"})
assert a["snapshot_id"]==b["snapshot_id"];s=DecisionOutcomeSnapshotStore();s.save(a);s.save(a);assert len(s.list())==1
print("EI_81615_SNAPSHOT_GATE_PASS = True")