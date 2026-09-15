from copy import deepcopy
class VerificationAuditLog:
    def __init__(self): self._events=[]
    def append(self,verification_id,event_type,payload):
        row={"verification_id":str(verification_id),"event_type":str(event_type).upper(),"payload":deepcopy(payload or {}),"sequence":len(self._events)+1,"immutable":True}
        self._events.append(row); return deepcopy(row)
    def list(self,verification_id=None):
        rows=self._events if verification_id is None else [x for x in self._events if x["verification_id"]==str(verification_id)]
        return deepcopy(rows)
