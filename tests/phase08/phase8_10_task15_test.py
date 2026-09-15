from executive_policy_outcome_snapshot import *
p={"proposal_id":"p1","created_at":"2026-08-23"};a=build_policy_outcome_snapshot(p);b=build_policy_outcome_snapshot({**p,"created_at":"2026-08-24"})
assert a["snapshot_id"]==b["snapshot_id"];s=PolicyOutcomeSnapshotStore();s.save(a);s.save(a);assert len(s.list())==1
print("EI_81015_SNAPSHOT_GATE_PASS = True")