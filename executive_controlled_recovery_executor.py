class ControlledRecoveryExecutorRegistry:
    def __init__(self): self._handlers={}
    def register(self,recovery_type,handler): self._handlers[str(recovery_type).upper()]=handler
    def execute(self,recovery_type,target,parameters,context):
        r=str(recovery_type).upper()
        h=self._handlers.get(r)
        if h is None: return {"status":"BLOCKED","failure_code":"RECOVERY_TYPE_NOT_ALLOWED"}
        return h(target,parameters,context)
