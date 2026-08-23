from executive_policy_change_snapshot import *
p={"proposal_id":"p1","created_at":"2026-08-23"};a=build_policy_change_snapshot(p);b=build_policy_change_snapshot({**p,"created_at":"2026-08-24"})
assert a["snapshot_id"]==b["snapshot_id"];s=PolicyChangeSnapshotStore();s.save(a);s.save(a);assert len(s.list())==1
print("EI_8815_SNAPSHOT_GATE_PASS = True")