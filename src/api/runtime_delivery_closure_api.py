from copy import deepcopy
class RuntimeDeliveryClosureAPI:
    def __init__(self,closures,reconciliations):
        self._closures={str(x.get("delivery_closure_record_id")):deepcopy(x) for x in (closures or []) if x.get("delivery_closure_record_id")}
        self._reconciliations={str(x.get("delivery_reconciliation_record_id")):deepcopy(x) for x in (reconciliations or []) if x.get("delivery_reconciliation_record_id")}
    def get_closure(self,rid):
        r=self._closures.get(str(rid)); return {"ok":True,"data":deepcopy(r)} if r else {"ok":False,"error":{"code":"DELIVERY_CLOSURE_NOT_FOUND"}}
    def get_by_execution(self,eid): return {"ok":True,"data":[deepcopy(v) for v in self._closures.values() if str(v.get("publish_execution_record_id"))==str(eid)]}
    def get_by_resource(self,rid): return {"ok":True,"data":[deepcopy(v) for v in self._closures.values() if str(v.get("external_resource_id"))==str(rid)]}
    def get_reconciliation(self,rid):
        r=self._reconciliations.get(str(rid)); return {"ok":True,"data":deepcopy(r)} if r else {"ok":False,"error":{"code":"DELIVERY_RECONCILIATION_NOT_FOUND"}}
