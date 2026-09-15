from executive_corrective_decision_snapshot import *
p={"corrective_decision_id":"cd1","created_at":"2026-08-23"};a=build_corrective_decision_snapshot(p);b=build_corrective_decision_snapshot({**p,"created_at":"2026-08-24"})
assert a["snapshot_id"]==b["snapshot_id"];s=CorrectiveDecisionSnapshotStore();s.save(a);s.save(a);assert len(s.list())==1
print("EI_81815_SNAPSHOT_GATE_PASS = True")