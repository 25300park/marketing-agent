from src.api.executive_portfolio_api import *
api=ExecutivePortfolioAPI({"items":[{"item_id":"a"}],"summary":{"total_items":1}})
assert api.get_item("a")["ok"] is True and all(m=="GET" for m,_ in API_ROUTES)
assert not hasattr(api,"execute") and not hasattr(api,"approve")
print("EI_8517_API_GATE_PASS = True")