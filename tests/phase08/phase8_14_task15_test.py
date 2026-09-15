from executive_decision_preparation_snapshot import *
p={"validation_id":"v1","created_at":"2026-08-23"};a=build_decision_preparation_snapshot(p);b=build_decision_preparation_snapshot({**p,"created_at":"2026-08-24"})
assert a["snapshot_id"]==b["snapshot_id"];s=DecisionPreparationSnapshotStore();s.save(a);s.save(a);assert len(s.list())==1
print("EI_81415_SNAPSHOT_GATE_PASS = True")