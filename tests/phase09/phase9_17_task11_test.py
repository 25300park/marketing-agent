from executive_controlled_recovery_executor import ControlledRecoveryExecutorRegistry
reg=ControlledRecoveryExecutorRegistry()
reg.register("RETRY", lambda target,parameters,context: {"status":"SUCCEEDED","applied_parameters":parameters,"observed_outcome":{"state":"SUCCEEDED"}})
r=reg.execute("RETRY",{"id":"s1"},{"step":"failed_only"},{})
assert r["status"]=="SUCCEEDED"
r2=reg.execute("MANUAL_INTERVENTION",{"id":"s1"},{},{})
assert r2["status"]=="BLOCKED"
print("P917_TASK_11_EXECUTOR = PASS")