from src.foundations.executive_portfolio_read_model import build_portfolio_read_model
r=build_portfolio_read_model([{"item_id":"a","rank":1,"readiness":"READY"}])
assert r["summary"]["total_items"]==1 and r["summary"]["ready_items"]==1
print("EI_8516_READ_MODEL_GATE_PASS = True")