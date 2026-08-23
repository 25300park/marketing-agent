from executive_controlled_execution_result import build_execution_result
r=build_execution_result(execution_id="x1",preparation_id="p1",authorization_id="a1",action_type="PAUSE_CAMPAIGN",target={"id":"c1"},started_at="t1",completed_at="t2",execution_state="SUCCEEDED",requested_parameters={"mode":"PAUSE"},applied_parameters={"mode":"PAUSE"},result_summary="ok",failure_code=None,failure_reason=None,evidence_refs=["e1"],rollback_required=False,rollback_reason=None)
assert r["immutable"] is True and r["execution_state"]=="SUCCEEDED"
print("P913_TASK_12_RESULT = PASS")