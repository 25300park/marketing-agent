from copy import deepcopy
class RuntimePublishVerificationAPI:
    def __init__(self,rows):
        self._rows={str(x.get("publish_verification_record_id")):deepcopy(x) for x in (rows or []) if x.get("publish_verification_record_id")}
    def get_verifications(self): return {"ok":True,"data":[deepcopy(v) for _,v in sorted(self._rows.items())]}
    def get_verification(self,rid):
        r=self._rows.get(str(rid))
        return {"ok":True,"data":deepcopy(r)} if r else {"ok":False,"error":{"code":"PUBLISH_VERIFICATION_NOT_FOUND"}}
    def get_by_execution(self,eid): return {"ok":True,"data":[deepcopy(v) for v in self._rows.values() if str(v.get("publish_execution_record_id"))==str(eid)]}
    def get_by_resource(self,rid): return {"ok":True,"data":[deepcopy(v) for v in self._rows.values() if str(v.get("external_resource_id"))==str(rid)]}
