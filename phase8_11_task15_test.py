from executive_policy_archive_snapshot import *
p={"policy_id":"p1","version":"v1","created_at":"2026-08-23"};a=build_archive_snapshot(p);b=build_archive_snapshot({**p,"created_at":"2026-08-24"})
assert a["snapshot_id"]==b["snapshot_id"];s=ArchiveSnapshotStore();s.save(a);s.save(a);assert len(s.list())==1
print("EI_81115_SNAPSHOT_GATE_PASS = True")