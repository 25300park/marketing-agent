class ControlledExecutorRegistry:
    def __init__(self): self._handlers={}
    def register(self,action_type,handler): self._handlers[str(action_type).upper()]=handler
    def execute(self,action_type,target,parameters,context):
        a=str(action_type).upper()
        h=self._handlers.get(a)
        if h is None: return {"status":"BLOCKED","failure_code":"ACTION_NOT_ALLOWED"}
        return h(target,parameters,context)
