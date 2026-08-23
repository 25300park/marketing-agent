from executive_recommendation_snapshot import *
p={"recommendation_id":"r1","state":"READY_FOR_REVIEW","created_at":"2026-08-23"}
a=build_recommendation_snapshot(p);b=build_recommendation_snapshot({**p,"created_at":"2026-08-24"})
assert a["snapshot_id"]==b["snapshot_id"]
s=RecommendationSnapshotStore();s.save(a);s.save(a);assert len(s.list())==1
print("EI_8313_SNAPSHOT_GATE_PASS = True")