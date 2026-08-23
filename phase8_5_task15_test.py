from executive_portfolio_snapshot import *
p={"portfolio_id":"p1","created_at":"2026-08-23"};a=build_portfolio_snapshot(p);b=build_portfolio_snapshot({**p,"created_at":"2026-08-24"})
assert a["snapshot_id"]==b["snapshot_id"];s=PortfolioSnapshotStore();s.save(a);s.save(a);assert len(s.list())==1
print("EI_8515_SNAPSHOT_GATE_PASS = True")