from copy import deepcopy
class ExecutionAuditLog:
    def __init__(self): self._events=[]
    def append(self,execution_id,event_type,payload):
        row={"execution_id":str(execution_id),"event_type":str(event_type).upper(),"payload":deepcopy(payload or {}),"sequence":len(self._events)+1,"immutable":True}
        self._events.append(row); return deepcopy(row)
    def list(self,execution_id=None):
        rows=self._events if execution_id is None else [x for x in self._events if x["execution_id"]==str(execution_id)]
        return deepcopy(rows)
