from copy import deepcopy
API_VERSION="EXECUTIVE_PORTFOLIO_API/v1"
API_ROUTES=(("GET","/api/executive/portfolio"),("GET","/api/executive/portfolio/<item_id>"),("GET","/api/executive/portfolio/summary"))

class ExecutivePortfolioAPI:
    def __init__(self,read_model): self._read_model=deepcopy(read_model)
    def get_portfolio(self): return {"ok":True,"data":deepcopy(self._read_model)}
    def get_item(self,item_id):
        for item in self._read_model.get("items",[]):
            if item.get("item_id")==item_id: return {"ok":True,"data":deepcopy(item)}
        return {"ok":False,"error":{"code":"EXECUTIVE_PORTFOLIO_ITEM_NOT_FOUND"}}
    def get_summary(self): return {"ok":True,"data":deepcopy(self._read_model.get("summary",{}))}
