from executive_controlled_execution_executor import ControlledExecutorRegistry
reg=ControlledExecutorRegistry()
reg.register("PAUSE_CAMPAIGN", lambda target,parameters,context: {"status":"SUCCEEDED","applied_parameters":parameters})
r=reg.execute("PAUSE_CAMPAIGN",{"id":"c1"},{"mode":"PAUSE"},{})
assert r["status"]=="SUCCEEDED"
r2=reg.execute("CHANGE_BUDGET",{"id":"c1"},{"amount":1},{})
assert r2["status"]=="BLOCKED"
print("P913_TASK_11_EXECUTOR = PASS")