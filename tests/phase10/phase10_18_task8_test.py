from src.orchestration.runtime_operations_publish_preparation import integrate_publish_preparation
r=integrate_publish_preparation(publish_preparation_id="pp1",preparation_state="PREPARED")
assert r["preparation_state"]=="PREPARED"
print("P1018_TASK_08_PREPARATION = PASS")