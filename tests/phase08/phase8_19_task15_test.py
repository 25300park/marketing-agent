from executive_corrective_governance_snapshot import *
p={"record_id":"cr1","created_at":"2026-08-23"};a=build_corrective_governance_snapshot(p);b=build_corrective_governance_snapshot({**p,"created_at":"2026-08-24"})
assert a["snapshot_id"]==b["snapshot_id"];s=CorrectiveGovernanceSnapshotStore();s.save(a);s.save(a);assert len(s.list())==1
print("EI_81915_SNAPSHOT_GATE_PASS = True")