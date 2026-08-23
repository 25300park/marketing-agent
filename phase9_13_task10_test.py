from executive_controlled_execution_plan import build_execution_plan
r=build_execution_plan(execution_id="x1",authorization_id="a1",preparation_id="p1",action_type="PAUSE_CAMPAIGN",target={"type":"CAMPAIGN","id":"c1"},parameters={"mode":"PAUSE"},rollback={"required":True})
assert r["execution_state"]=="READY" and r["immutable"] is True
print("P913_TASK_10_PLAN = PASS")