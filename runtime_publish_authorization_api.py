from copy import deepcopy
class RuntimePublishAuthorizationAPI:
    def __init__(self,rows):
        self._rows={str(x.get("publish_authorization_record_id")):deepcopy(x) for x in (rows or []) if x.get("publish_authorization_record_id")}
    def get_authorizations(self): return {"ok":True,"data":[deepcopy(v) for _,v in sorted(self._rows.items())]}
    def get_authorization(self,rid):
        r=self._rows.get(str(rid)); return {"ok":True,"data":deepcopy(r)} if r else {"ok":False,"error":{"code":"PUBLISH_AUTHORIZATION_NOT_FOUND"}}
    def get_by_preparation(self,pid): return {"ok":True,"data":[deepcopy(v) for v in self._rows.values() if str(v.get("publish_preparation_id"))==str(pid)]}
    def decision_payload_contract(self): return ["decision","decision_note"]
