from executive_scenario_snapshot import *
p={"option_id":"o1","rank":1,"created_at":"2026-08-23"};a=build_scenario_snapshot(p);b=build_scenario_snapshot({**p,"created_at":"2026-08-24"})
assert a["snapshot_id"]==b["snapshot_id"]
s=ScenarioSnapshotStore();s.save(a);s.save(a);assert len(s.list())==1
print("EI_8415_SNAPSHOT_GATE_PASS = True")